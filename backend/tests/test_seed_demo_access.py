import os
import uuid
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import func, select

from api import db as database
from api import seed_demo_access
from api.auth import SESSION_COOKIE, verify_password
from api.db import Account, SessionRecord, Task, get_session_factory
from api.main import app

SEED_CREDENTIAL = "Seed Password 42"  # nosec B105
IGNORED_SEED_CREDENTIAL = "Ignored New Password"  # nosec B105
REPLACEMENT_SEED_CREDENTIAL = "Replacement Seed Password"  # nosec B105


def configure_seed_env(
    monkeypatch: pytest.MonkeyPatch,
    database_url: str,
    *,
    email: str | None = None,
    password: str = SEED_CREDENTIAL,
    role: str = "preview-admin",
    initial_login: str = "true",
    force_reset: str = "false",
) -> str:
    work_email = email or f"seed-{uuid.uuid4().hex}@example.com"
    monkeypatch.setenv("DATABASE_URL", database_url)
    monkeypatch.setenv("SEED_ADMIN_EMAIL", work_email)
    monkeypatch.setenv("SEED_ADMIN_PASSWORD", password)
    monkeypatch.setenv("SEED_ADMIN_ROLE", role)
    monkeypatch.setenv("SEED_INITIAL_LOGIN", initial_login)
    monkeypatch.setenv("SEED_ADMIN_FORCE_RESET", force_reset)
    monkeypatch.delenv("APP_ENV", raising=False)
    monkeypatch.delenv("ENVIRONMENT", raising=False)
    database.reset_engine_cache()
    return work_email.strip().casefold()


@pytest.fixture(params=["sqlite", "postgresql"])
def configured_database_url(
    request: pytest.FixtureRequest,
    tmp_path: Path,
) -> str:
    if request.param == "sqlite":
        return f"sqlite:///{tmp_path / 'seed.sqlite3'}"

    database_url = os.environ.get("TEST_POSTGRESQL_DATABASE_URL")
    if not database_url:
        pytest.skip("TEST_POSTGRESQL_DATABASE_URL is not configured.")
    return database_url


def task_rows(account_id: str) -> list[tuple[str, bool]]:
    factory = get_session_factory()
    with factory() as db:
        return list(
            db.execute(
                select(Task.title, Task.completed)
                .where(Task.owner_account_id == account_id)
                .order_by(Task.title),
            ),
        )


# feature_id=FEAT-001 run_id=a9a6b88af3c94333bd312aeaadb1d69f
# task_id=TASK-002 AC-004 verifies fresh and repeated preview seeds are idempotent.
def test_seed_creates_login_and_examples_once(
    configured_database_url: str,
    monkeypatch: pytest.MonkeyPatch,
):
    email = configure_seed_env(monkeypatch, configured_database_url)

    first = seed_demo_access.main()
    second = seed_demo_access.main()

    factory = get_session_factory()
    with factory() as db:
        account_count = db.scalar(
            select(func.count())
            .select_from(Account)
            .where(Account.email == email),
        )
        account = db.scalar(select(Account).where(Account.email == email))
        task_count = db.scalar(
            select(func.count())
            .select_from(Task)
            .where(Task.owner_account_id == account.id),
        )

    assert first == 0  # nosec B101
    assert second == 0  # nosec B101
    assert account_count == 1  # nosec B101
    assert task_count == 2  # nosec B101
    assert account.email == email  # nosec B101
    assert account.role == "preview-admin"  # nosec B101
    assert verify_password(SEED_CREDENTIAL, account.password_hash)  # nosec B101
    assert task_rows(account.id) == [  # nosec B101
        (seed_demo_access.COMPLETE_SEED_TITLE, True),
        (seed_demo_access.OPEN_SEED_TITLE, False),
    ]


# feature_id=FEAT-001 run_id=a9a6b88af3c94333bd312aeaadb1d69f
# task_id=TASK-002 AC-004 verifies rerun does not overwrite existing values.
def test_seed_rerun_leaves_existing_account_and_tasks_unchanged(
    configured_database_url: str,
    monkeypatch: pytest.MonkeyPatch,
):
    email = configure_seed_env(monkeypatch, configured_database_url)
    assert seed_demo_access.main() == 0  # nosec B101

    factory = get_session_factory()
    with factory() as db:
        account = db.scalar(select(Account).where(Account.email == email))
        account.role = "employee"
        db.scalar(
            select(Task).where(
                Task.owner_account_id == account.id,
                Task.title == seed_demo_access.OPEN_SEED_TITLE,
            ),
        ).completed = True
        db.commit()

    monkeypatch.setenv("SEED_ADMIN_PASSWORD", IGNORED_SEED_CREDENTIAL)
    monkeypatch.setenv("SEED_ADMIN_ROLE", "ignored-role")
    assert seed_demo_access.main() == 0  # nosec B101

    with factory() as db:
        account = db.scalar(select(Account).where(Account.email == email))
        open_task = db.scalar(
            select(Task).where(
                Task.owner_account_id == account.id,
                Task.title == seed_demo_access.OPEN_SEED_TITLE,
            ),
        )

    assert account.role == "employee"  # nosec B101
    assert verify_password(SEED_CREDENTIAL, account.password_hash)  # nosec B101
    assert open_task.completed is True  # nosec B101


# feature_id=FEAT-001 run_id=a9a6b88af3c94333bd312aeaadb1d69f
# task_id=TASK-002 AC-004 verifies explicit reset changes password and revokes sessions.
def test_seed_force_reset_updates_password_and_revokes_sessions(
    configured_database_url: str,
    monkeypatch: pytest.MonkeyPatch,
):
    email = configure_seed_env(monkeypatch, configured_database_url)
    assert seed_demo_access.main() == 0  # nosec B101

    with TestClient(app) as client:
        response = client.post(
            "/api/session",
            json={
                "email": email,
                "password": SEED_CREDENTIAL,
            },
            headers={"Origin": "http://testserver"},
        )
        assert response.status_code == 204  # nosec B101

    monkeypatch.setenv("SEED_ADMIN_PASSWORD", REPLACEMENT_SEED_CREDENTIAL)
    monkeypatch.setenv("SEED_ADMIN_FORCE_RESET", "true")
    assert seed_demo_access.main() == 0  # nosec B101

    factory = get_session_factory()
    with factory() as db:
        account = db.scalar(select(Account).where(Account.email == email))
        open_sessions = db.scalar(
            select(func.count())
            .select_from(SessionRecord)
            .where(SessionRecord.account_id == account.id)
            .where(SessionRecord.revoked_at.is_(None)),
        )

    assert verify_password(REPLACEMENT_SEED_CREDENTIAL, account.password_hash)  # nosec B101
    assert open_sessions == 0  # nosec B101


# feature_id=FEAT-001 run_id=a9a6b88af3c94333bd312aeaadb1d69f
# task_id=TASK-002 AC-005 verifies API sign-in uses the seeded verifier and samples.
def test_seeded_account_signs_in_and_lists_same_database_samples(
    configured_database_url: str,
    monkeypatch: pytest.MonkeyPatch,
):
    email = configure_seed_env(monkeypatch, configured_database_url)
    assert seed_demo_access.main() == 0  # nosec B101

    with TestClient(app) as client:
        sign_in = client.post(
            "/api/session",
            json={
                "email": email,
                "password": SEED_CREDENTIAL,
            },
            headers={"Origin": "http://testserver"},
        )
        tasks = client.get("/api/tasks")

    assert sign_in.status_code == 204  # nosec B101
    assert SESSION_COOKIE in sign_in.cookies  # nosec B101
    assert tasks.status_code == 200  # nosec B101
    assert tasks.headers["X-Employee-Email"] == email  # nosec B101
    assert {task["completed"] for task in tasks.json()} == {False, True}  # nosec B101
    assert {task["title"] for task in tasks.json()} == {  # nosec B101
        seed_demo_access.OPEN_SEED_TITLE,
        seed_demo_access.COMPLETE_SEED_TITLE,
    }


# feature_id=FEAT-001 run_id=a9a6b88af3c94333bd312aeaadb1d69f
# task_id=TASK-002 AC-006 verifies credentials appear only in preview opt-in mode.
def test_preview_credentials_endpoint_requires_preview_opt_in(
    client: TestClient,
    monkeypatch: pytest.MonkeyPatch,
):
    hidden = client.get("/api/preview/login-credentials")

    monkeypatch.setenv("SHOW_LOGIN_CREDENTIALS", "true")
    monkeypatch.setenv("SEED_ADMIN_EMAIL", "seed.user@example.com")
    monkeypatch.setenv("SEED_ADMIN_PASSWORD", SEED_CREDENTIAL)
    monkeypatch.setenv("SEED_ADMIN_ROLE", "preview-admin")
    shown = client.get("/api/preview/login-credentials")

    monkeypatch.setenv("APP_ENV", "production")
    production = client.get("/api/preview/login-credentials")

    assert hidden.status_code == 404  # nosec B101
    assert shown.status_code == 200  # nosec B101
    assert shown.headers["Cache-Control"] == "no-store"  # nosec B101
    assert shown.json() == {  # nosec B101
        "email": "seed.user@example.com",
        "role": "preview-admin",
        "password": SEED_CREDENTIAL,
    }
    assert production.status_code == 404  # nosec B101


# feature_id=FEAT-001 run_id=a9a6b88af3c94333bd312aeaadb1d69f
# task_id=TASK-002 AC-004 verifies DB failures return non-zero actionable errors.
def test_seed_database_failure_exits_nonzero_with_sanitized_error(
    configured_database_url: str,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
):
    configure_seed_env(monkeypatch, configured_database_url)

    def fail_schema() -> None:
        raise RuntimeError("postgresql://user:secret@example.invalid/db")

    monkeypatch.setattr(seed_demo_access, "create_schema", fail_schema)

    result = seed_demo_access.main()
    captured = capsys.readouterr()

    assert result == 1  # nosec B101
    assert "Check database URL" in captured.err  # nosec B101
    assert "secret" not in captured.err  # nosec B101
