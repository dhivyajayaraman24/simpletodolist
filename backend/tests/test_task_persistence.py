from sqlalchemy import func, select

from api.db import Task, get_session_factory
from tests.conftest import make_account, sign_in


# feature_id=FEAT-001 run_id=a9a6b88af3c94333bd312aeaadb1d69f
# task_id=TASK-001 AC-001 verifies FastAPI answers the health endpoint.
def test_health_endpoint(client):
    response = client.get("/api/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


# feature_id=FEAT-001 run_id=a9a6b88af3c94333bd312aeaadb1d69f
# task_id=TASK-001 AC-002 verifies reads start empty and valid titles persist.
def test_signed_in_employee_lists_and_creates_persisted_open_task(client):
    make_account()
    assert sign_in(client).status_code == 204

    empty_list = client.get("/api/tasks")
    created = client.post(
        "/api/tasks",
        json={"title": "  Confirm the supply order  "},
        headers={"Origin": "http://testserver"},
    )
    populated_list = client.get("/api/tasks")

    assert empty_list.status_code == 200
    assert empty_list.json() == []
    assert empty_list.headers["X-Employee-Email"] == "employee@example.com"
    assert created.status_code == 201
    assert created.json()["title"] == "Confirm the supply order"
    assert created.json()["completed"] is False
    assert populated_list.json() == [created.json()]

    factory = get_session_factory()
    with factory() as db:
        stored_count = db.scalar(select(func.count()).select_from(Task))
    assert stored_count == 1


# feature_id=FEAT-001 run_id=a9a6b88af3c94333bd312aeaadb1d69f
# task_id=TASK-001 AC-002 verifies invalid title creates no task.
def test_invalid_title_creates_no_task(client):
    make_account()
    assert sign_in(client).status_code == 204

    response = client.post(
        "/api/tasks",
        json={"title": "   "},
        headers={"Origin": "http://testserver"},
    )

    factory = get_session_factory()
    with factory() as db:
        stored_count = db.scalar(select(func.count()).select_from(Task))

    assert response.status_code == 422
    assert stored_count == 0


def test_signed_out_and_cross_account_reads_are_denied_or_isolated(client):
    assert client.get("/api/tasks").status_code == 401

    first = make_account(email="one@example.com", password="One Password")
    make_account(email="two@example.com", password="Two Password")
    factory = get_session_factory()
    with factory() as db:
        db.add(Task(owner_account_id=first.id, title="Private task"))
        db.commit()

    second_sign_in = sign_in(
        client,
        email="two@example.com",
        password="Two Password",
    )
    response = client.get("/api/tasks")

    assert second_sign_in.status_code == 204
    assert response.status_code == 200
    assert response.json() == []
