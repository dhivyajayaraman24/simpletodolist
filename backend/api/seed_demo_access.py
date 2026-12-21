"""Seed preview login access and sample tasks from environment values."""

from __future__ import annotations

import sys

from pydantic import ValidationError
from sqlalchemy import select, update
from sqlalchemy.exc import SQLAlchemyError

from api.auth import hash_password
from api.db import (
    Account,
    SessionRecord,
    Task,
    canonical_email,
    create_schema,
    session_scope,
    utc_now,
)
from api.settings import SeedPreviewSettings

OPEN_SEED_TITLE = "Preview seed: open task"
COMPLETE_SEED_TITLE = "Preview seed: completed task"
SEED_FAILURE = (
    "Could not seed preview access. Check database URL, schema "
    "permissions, and seed configuration."
)


def _seed_task_missing(
    account: Account,
    title: str,
    completed: bool,
) -> Task | None:
    for task in account.tasks:
        if task.title == title:
            return None
    return Task(
        owner_account_id=account.id,
        title=title,
        completed=completed,
    )


def seed_preview_access(
    email: str,
    password: str,
    role: str,
    force_reset: bool,
) -> None:
    """Create preview login and deterministic samples in one transaction."""

    work_email = canonical_email(email)
    with session_scope() as db:
        account = db.scalar(select(Account).where(Account.email == work_email))
        if account is None:
            account = Account(
                email=work_email,
                password_hash=hash_password(password),
                role=role,
                is_active=True,
            )
            db.add(account)
            db.flush()
        elif force_reset:
            account.password_hash = hash_password(password)
            db.execute(
                update(SessionRecord)
                .where(SessionRecord.account_id == account.id)
                .where(SessionRecord.revoked_at.is_(None))
                .values(revoked_at=utc_now()),
            )

        open_task = _seed_task_missing(account, OPEN_SEED_TITLE, completed=False)
        complete_task = _seed_task_missing(
            account,
            COMPLETE_SEED_TITLE,
            completed=True,
        )
        for task in (open_task, complete_task):
            if task is not None:
                db.add(task)


def main() -> int:
    try:
        settings = SeedPreviewSettings()
    except ValidationError:
        print("Preview login seed configuration is invalid.", file=sys.stderr)
        return 1

    if settings.production:
        print(
            "Preview login seed is not allowed in production.",
            file=sys.stderr,
        )
        return 1
    if not settings.seed_initial_login:
        return 0
    if not settings.seed_admin_email or not settings.seed_admin_password:
        print("SEED_ADMIN_EMAIL and SEED_ADMIN_PASSWORD are required.", file=sys.stderr)
        return 1

    try:
        create_schema()
        seed_preview_access(
            email=settings.seed_admin_email,
            password=settings.seed_admin_password,
            role=settings.seed_admin_role,
            force_reset=settings.seed_admin_force_reset,
        )
    except (RuntimeError, SQLAlchemyError):
        print(SEED_FAILURE, file=sys.stderr)
        return 1

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
