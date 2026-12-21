from sqlalchemy import func, select

from api.accounts import offboard_account, provision_account, reset_password
from api.auth import verify_password
from api.db import Account, SessionRecord, Task, get_session_factory
from tests.conftest import make_account, sign_in

NEW_ACCOUNT_CREDENTIAL = "Secret 42"  # nosec B105
REPLACEMENT_CREDENTIAL = "Replacement 42"  # nosec B105


# feature_id=FEAT-001 run_id=a9a6b88af3c94333bd312aeaadb1d69f
# task_id=TASK-001 AC-003 verifies staff provisioning stores active accounts.
def test_operator_can_provision_account_without_public_route(client):
    account = provision_account(
        email="New.Employee@Example.com ",
        password=NEW_ACCOUNT_CREDENTIAL,
        role="employee",
        operator="staff-1",
    )

    factory = get_session_factory()
    with factory() as db:
        saved = db.scalar(select(Account).where(Account.id == account.id))

    public_probe = client.get("/api/accounts")
    assert saved.email == "new.employee@example.com"  # nosec B101
    assert saved.is_active is True  # nosec B101
    assert verify_password(NEW_ACCOUNT_CREDENTIAL, saved.password_hash)  # nosec B101
    assert public_probe.status_code == 404  # nosec B101


# feature_id=FEAT-001 run_id=a9a6b88af3c94333bd312aeaadb1d69f
# task_id=TASK-001 AC-003 verifies reset updates verifier and revokes sessions.
def test_operator_reset_updates_verifier_and_revokes_sessions(client):
    make_account()
    assert sign_in(client).status_code == 204  # nosec B101

    reset_password(
        email="employee@example.com",
        password=REPLACEMENT_CREDENTIAL,
        operator="staff-1",
    )

    factory = get_session_factory()
    with factory() as db:
        account = db.scalar(select(Account))
        open_sessions = db.scalar(
            select(func.count())
            .select_from(SessionRecord)
            .where(SessionRecord.revoked_at.is_(None)),
        )

    assert verify_password(REPLACEMENT_CREDENTIAL, account.password_hash)  # nosec B101
    assert open_sessions == 0  # nosec B101


# feature_id=FEAT-001 run_id=a9a6b88af3c94333bd312aeaadb1d69f
# task_id=TASK-001 AC-003 verifies offboarding disables access and deletes tasks.
def test_operator_offboard_revokes_sessions_and_deletes_live_tasks(client):
    account = make_account()
    assert sign_in(client).status_code == 204  # nosec B101
    factory = get_session_factory()
    with factory() as db:
        db.add(Task(owner_account_id=account.id, title="Close register"))
        db.commit()

    offboard_account(email="employee@example.com", operator="staff-1")

    with factory() as db:
        saved = db.scalar(select(Account))
        session_count = db.scalar(
            select(func.count()).select_from(SessionRecord),
        )
        task_count = db.scalar(select(func.count()).select_from(Task))

    assert saved.is_active is False  # nosec B101
    assert session_count == 1  # nosec B101
    assert task_count == 0  # nosec B101
    assert client.get("/api/tasks").status_code == 401  # nosec B101
