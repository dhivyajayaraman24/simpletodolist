"""Seed preview login access from backend environment values."""

from __future__ import annotations

import os
import sys

from sqlalchemy import select
from sqlalchemy.exc import SQLAlchemyError

from api.accounts import AccountOperationError, provision_account, reset_password
from api.auth import hash_password
from api.db import Account, canonical_email, create_schema, session_scope


def main() -> int:
    email = os.environ.get("SEED_ADMIN_EMAIL")
    password = os.environ.get("SEED_ADMIN_PASSWORD")
    role = os.environ.get("SEED_ADMIN_ROLE", "employee")
    initial_login = os.environ.get("SEED_INITIAL_LOGIN", "true").casefold()
    force_reset = os.environ.get("SEED_ADMIN_FORCE_RESET", "false").casefold()

    if initial_login not in {"1", "true", "yes"}:
        return 0
    if not email or not password:
        print("SEED_ADMIN_EMAIL and SEED_ADMIN_PASSWORD are required.", file=sys.stderr)
        return 1

    try:
        create_schema()
        work_email = canonical_email(email)
        with session_scope() as db:
            account = db.scalar(select(Account).where(Account.email == work_email))

        if account is None:
            provision_account(
                email=work_email,
                password=password,
                role=role,
                operator="seed",
            )
        elif force_reset in {"1", "true", "yes"}:
            reset_password(email=work_email, password=password, operator="seed")
        else:
            with session_scope() as db:
                current = db.scalar(select(Account).where(Account.email == work_email))
                if current is not None and not current.password_hash:
                    current.password_hash = hash_password(password)
    except (AccountOperationError, SQLAlchemyError) as exc:
        print(f"Could not seed preview access: {exc}", file=sys.stderr)
        return 1

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
