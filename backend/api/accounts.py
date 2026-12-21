"""Operator-only account lifecycle tooling."""

from __future__ import annotations

import argparse
import getpass
import logging
import sys

from sqlalchemy import delete, select, update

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

logger = logging.getLogger("api.accounts")


class AccountOperationError(RuntimeError):
    """Raised when an operator account command cannot be completed."""


def provision_account(
    email: str,
    password: str,
    role: str = "employee",
    operator: str = "operator",
) -> Account:
    work_email = canonical_email(email)
    with session_scope() as db:
        existing = db.scalar(select(Account).where(Account.email == work_email))
        if existing is not None:
            raise AccountOperationError("Account already exists.")

        account = Account(
            email=work_email,
            password_hash=hash_password(password),
            role=role,
            is_active=True,
        )
        db.add(account)
        db.flush()
        logger.info(
            "staff_action",
            extra={
                "action": "provision",
                "operator": operator,
                "account_id": account.id,
            },
        )
        return account


def reset_password(
    email: str,
    password: str,
    operator: str = "operator",
) -> None:
    work_email = canonical_email(email)
    with session_scope() as db:
        account = db.scalar(select(Account).where(Account.email == work_email))
        if account is None:
            raise AccountOperationError("Account not found.")

        account.password_hash = hash_password(password)
        db.execute(
            update(SessionRecord)
            .where(SessionRecord.account_id == account.id)
            .where(SessionRecord.revoked_at.is_(None))
            .values(revoked_at=utc_now()),
        )
        logger.info(
            "staff_action",
            extra={
                "action": "reset_password",
                "operator": operator,
                "account_id": account.id,
            },
        )


def offboard_account(email: str, operator: str = "operator") -> None:
    work_email = canonical_email(email)
    with session_scope() as db:
        account = db.scalar(select(Account).where(Account.email == work_email))
        if account is None:
            raise AccountOperationError("Account not found.")

        account.is_active = False
        db.execute(
            update(SessionRecord)
            .where(SessionRecord.account_id == account.id)
            .where(SessionRecord.revoked_at.is_(None))
            .values(revoked_at=utc_now()),
        )
        db.execute(delete(Task).where(Task.owner_account_id == account.id))
        logger.info(
            "staff_action",
            extra={
                "action": "offboard",
                "operator": operator,
                "account_id": account.id,
            },
        )


def _read_password(confirm: bool) -> str:
    password = getpass.getpass("Password: ")
    if confirm:
        repeated = getpass.getpass("Confirm password: ")
        if password != repeated:
            raise AccountOperationError("Passwords do not match.")
    if not password:
        raise AccountOperationError("Password is required.")
    return password


def main() -> int:
    parser = argparse.ArgumentParser(description="Employee account tooling")
    parser.add_argument(
        "--operator",
        default="operator",
        help="Minimum necessary operator identifier for platform logs.",
    )
    subparsers = parser.add_subparsers(dest="command", required=True)

    provision = subparsers.add_parser("provision")
    provision.add_argument("--email", required=True)
    provision.add_argument("--role", default="employee")

    reset = subparsers.add_parser("reset")
    reset.add_argument("--email", required=True)

    offboard = subparsers.add_parser("offboard")
    offboard.add_argument("--email", required=True)

    args = parser.parse_args()
    create_schema()

    try:
        if args.command == "provision":
            provision_account(
                email=args.email,
                password=_read_password(confirm=True),
                role=args.role,
                operator=args.operator,
            )
        elif args.command == "reset":
            reset_password(
                email=args.email,
                password=_read_password(confirm=True),
                operator=args.operator,
            )
        elif args.command == "offboard":
            offboard_account(email=args.email, operator=args.operator)
    except AccountOperationError as exc:
        print(str(exc), file=sys.stderr)
        return 1

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
