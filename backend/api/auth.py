"""Authentication, session cookies and cross-site request protection."""

from __future__ import annotations

import base64
import hashlib
import hmac
import logging
import secrets
from datetime import timedelta
from typing import Annotated
from urllib.parse import urlparse

from fastapi import APIRouter, Depends, HTTPException, Request, Response, status
from pydantic import BaseModel, ConfigDict
from sqlalchemy import select
from sqlalchemy.orm import Session

from api.db import (
    Account,
    SessionRecord,
    canonical_email,
    get_db,
    utc_now,
)
from api.settings import AuthSettings

SESSION_COOKIE = "employee_session"
GENERIC_SIGN_IN_ERROR = "Invalid email or password."
logger = logging.getLogger("api.auth")
router = APIRouter()
DatabaseSession = Annotated[Session, Depends(get_db)]


class SessionRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    email: str
    password: str


class SignInLimiter:
    """Small in-process throttle for repeated credential failures."""

    def __init__(self, max_attempts: int = 5, window_seconds: int = 300) -> None:
        self.max_attempts = max_attempts
        self.window_seconds = window_seconds
        self.failures: dict[str, list[float]] = {}

    def _key(self, email: str, request: Request) -> str:
        client = request.client.host if request.client else "unknown"
        return f"{client}:{canonical_email(email)}"

    def too_many(self, email: str, request: Request) -> bool:
        now = utc_now().timestamp()
        key = self._key(email, request)
        attempts = [
            value
            for value in self.failures.get(key, [])
            if now - value < self.window_seconds
        ]
        self.failures[key] = attempts
        return len(attempts) >= self.max_attempts

    def record_failure(self, email: str, request: Request) -> None:
        key = self._key(email, request)
        self.failures.setdefault(key, []).append(utc_now().timestamp())

    def record_success(self, email: str, request: Request) -> None:
        self.failures.pop(self._key(email, request), None)


settings = AuthSettings()
sign_in_limiter = SignInLimiter(
    max_attempts=settings.sign_in_max_attempts,
    window_seconds=settings.sign_in_window_seconds,
)


def hash_password(password: str) -> str:
    salt = secrets.token_bytes(16)
    iterations = 210_000
    digest = hashlib.pbkdf2_hmac(
        "sha256",
        password.encode("utf-8"),
        salt,
        iterations,
    )
    return "pbkdf2_sha256${}${}${}".format(
        iterations,
        base64.b64encode(salt).decode("ascii"),
        base64.b64encode(digest).decode("ascii"),
    )


def verify_password(password: str, verifier: str) -> bool:
    try:
        algorithm, iterations_text, salt_text, digest_text = verifier.split("$", 3)
        if algorithm != "pbkdf2_sha256":
            return False
        iterations = int(iterations_text)
        salt = base64.b64decode(salt_text.encode("ascii"))
        expected = base64.b64decode(digest_text.encode("ascii"))
    except (ValueError, TypeError):
        return False

    actual = hashlib.pbkdf2_hmac(
        "sha256",
        password.encode("utf-8"),
        salt,
        iterations,
    )
    return hmac.compare_digest(actual, expected)


def token_digest(token: str) -> str:
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def enforce_same_origin(request: Request) -> None:
    expected_host = request.headers.get("host")
    if not expected_host:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Request origin is not allowed.",
        )

    expected_scheme = request.headers.get("x-forwarded-proto", request.url.scheme)
    expected_scheme = expected_scheme.split(",", maxsplit=1)[0].strip()
    saw_origin_header = False

    for header in ("origin", "referer"):
        value = request.headers.get(header)
        if not value:
            continue
        saw_origin_header = True
        parsed = urlparse(value)
        if parsed.scheme != expected_scheme or parsed.netloc != expected_host:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Request origin is not allowed.",
            )

    if not saw_origin_header:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Request origin is not allowed.",
        )


def unauthenticated() -> HTTPException:
    return HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Authentication required.",
    )


def get_current_account(
    request: Request,
    db: DatabaseSession,
) -> Account:
    token = request.cookies.get(SESSION_COOKIE)
    if not token:
        raise unauthenticated()

    session = db.scalar(
        select(SessionRecord)
        .join(SessionRecord.account)
        .where(SessionRecord.token_digest == token_digest(token))
    )
    now = utc_now()
    if (
        session is None
        or session.revoked_at is not None
        or session.expires_at <= now
        or not session.account.is_active
    ):
        raise unauthenticated()

    return session.account


def make_sign_in_failure(email: str, request: Request, db: Session) -> HTTPException:
    db.rollback()
    sign_in_limiter.record_failure(email, request)
    logger.info(
        "sign_in",
        extra={"outcome": "failure", "email": canonical_email(email)},
    )
    return HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail=GENERIC_SIGN_IN_ERROR,
    )


@router.post("/api/session", status_code=status.HTTP_204_NO_CONTENT)
def create_session(
    payload: SessionRequest,
    request: Request,
    response: Response,
    db: DatabaseSession,
) -> Response:
    enforce_same_origin(request)
    email = canonical_email(payload.email)

    if sign_in_limiter.too_many(email, request):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=GENERIC_SIGN_IN_ERROR,
        )

    account = db.scalar(select(Account).where(Account.email == email))
    if (
        account is None
        or not account.is_active
        or not verify_password(payload.password, account.password_hash)
    ):
        raise make_sign_in_failure(email, request, db)

    raw_token = secrets.token_urlsafe(32)
    created_at = utc_now()
    expires_at = created_at + timedelta(seconds=settings.session_lifetime_seconds)
    db.add(
        SessionRecord(
            token_digest=token_digest(raw_token),
            account_id=account.id,
            expires_at=expires_at,
            created_at=created_at,
        ),
    )
    db.commit()
    sign_in_limiter.record_success(email, request)
    logger.info(
        "sign_in",
        extra={"outcome": "success", "account_id": account.id},
    )

    response.set_cookie(
        SESSION_COOKIE,
        raw_token,
        max_age=settings.session_lifetime_seconds,
        expires=settings.session_lifetime_seconds,
        secure=settings.cookie_secure,
        httponly=True,
        samesite="strict",
        path="/",
    )
    response.status_code = status.HTTP_204_NO_CONTENT
    return response


@router.delete("/api/session", status_code=status.HTTP_204_NO_CONTENT)
def delete_session(
    request: Request,
    response: Response,
    db: DatabaseSession,
) -> Response:
    enforce_same_origin(request)
    token = request.cookies.get(SESSION_COOKIE)

    if token:
        session = db.scalar(
            select(SessionRecord).where(
                SessionRecord.token_digest == token_digest(token),
            ),
        )
        if session is not None and session.revoked_at is None:
            session.revoked_at = utc_now()
            db.commit()

    response.delete_cookie(SESSION_COOKIE, path="/", samesite="strict")
    response.status_code = status.HTTP_204_NO_CONTENT
    return response
