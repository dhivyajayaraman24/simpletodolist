from sqlalchemy import func, select

from api.db import Task, get_session_factory
from tests.conftest import make_account, sign_in

ACCOUNT_ONE_CREDENTIAL = "One Password"  # nosec B105
ACCOUNT_TWO_CREDENTIAL = "Two Password"  # nosec B105


# feature_id=FEAT-001 run_id=a9a6b88af3c94333bd312aeaadb1d69f
# task_id=TASK-001 AC-001 verifies FastAPI answers the health endpoint.
def test_health_endpoint(client):
    response = client.get("/api/health")

    assert response.status_code == 200  # nosec B101
    assert response.json() == {"status": "ok"}  # nosec B101


# feature_id=FEAT-001 run_id=a9a6b88af3c94333bd312aeaadb1d69f
# task_id=TASK-001 AC-002 verifies reads start empty and valid titles persist.
def test_signed_in_employee_lists_and_creates_persisted_open_task(client):
    make_account()
    assert sign_in(client).status_code == 204  # nosec B101

    empty_list = client.get("/api/tasks")
    created = client.post(
        "/api/tasks",
        json={"title": "  Confirm the supply order  "},
        headers={"Origin": "http://testserver"},
    )
    populated_list = client.get("/api/tasks")

    assert empty_list.status_code == 200  # nosec B101
    assert empty_list.json() == []  # nosec B101
    assert empty_list.headers["X-Employee-Email"] == "employee@example.com"  # nosec B101
    assert created.status_code == 201  # nosec B101
    assert created.json()["title"] == "Confirm the supply order"  # nosec B101
    assert created.json()["completed"] is False  # nosec B101
    assert populated_list.json() == [created.json()]  # nosec B101

    factory = get_session_factory()
    with factory() as db:
        stored_count = db.scalar(select(func.count()).select_from(Task))
    assert stored_count == 1  # nosec B101


# feature_id=FEAT-001 run_id=a9a6b88af3c94333bd312aeaadb1d69f
# task_id=TASK-001 AC-002 verifies invalid title creates no task.
def test_invalid_title_creates_no_task(client):
    make_account()
    assert sign_in(client).status_code == 204  # nosec B101

    response = client.post(
        "/api/tasks",
        json={"title": "   "},
        headers={"Origin": "http://testserver"},
    )

    factory = get_session_factory()
    with factory() as db:
        stored_count = db.scalar(select(func.count()).select_from(Task))

    assert response.status_code == 422  # nosec B101
    assert stored_count == 0  # nosec B101


def test_signed_out_and_cross_account_reads_are_denied_or_isolated(client):
    assert client.get("/api/tasks").status_code == 401  # nosec B101

    first = make_account(email="one@example.com", password=ACCOUNT_ONE_CREDENTIAL)
    make_account(email="two@example.com", password=ACCOUNT_TWO_CREDENTIAL)
    factory = get_session_factory()
    with factory() as db:
        db.add(Task(owner_account_id=first.id, title="Private task"))
        db.commit()

    second_sign_in = sign_in(
        client,
        email="two@example.com",
        password=ACCOUNT_TWO_CREDENTIAL,
    )
    response = client.get("/api/tasks")

    assert second_sign_in.status_code == 204  # nosec B101
    assert response.status_code == 200  # nosec B101
    assert response.json() == []  # nosec B101
