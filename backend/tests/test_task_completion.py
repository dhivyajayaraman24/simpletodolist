from sqlalchemy import func, select

from api.db import Task, get_session_factory
from tests.conftest import make_account, sign_in

ACCOUNT_ONE_CREDENTIAL = "One Password"  # nosec B105
ACCOUNT_TWO_CREDENTIAL = "Two Password"  # nosec B105
ORIGIN = {"Origin": "http://testserver"}


def create_task(client, title: str):
    return client.post("/api/tasks", json={"title": title}, headers=ORIGIN)


def complete_task(client, task_id: str):
    return client.put(f"/api/tasks/{task_id}/completion", headers=ORIGIN)


def sign_out(client):
    return client.delete("/api/session", headers=ORIGIN)


def task_rows():
    factory = get_session_factory()
    with factory() as db:
        return list(db.scalars(select(Task).order_by(Task.title)))


# feature_id=FEAT-001 run_id=a9a6b88af3c94333bd312aeaadb1d69f
# task_id=TASK-004 AC-010 verifies completion persists into a fresh session.
def test_completion_persists_and_lists_as_complete_in_fresh_session(client):
    make_account()
    assert sign_in(client).status_code == 204  # nosec B101
    created = create_task(client, "Confirm the supply order")

    completed = complete_task(client, created.json()["id"])
    after_completion = client.get("/api/tasks")
    assert sign_out(client).status_code == 204  # nosec B101
    assert sign_in(client).status_code == 204  # nosec B101
    fresh_session = client.get("/api/tasks")

    assert completed.status_code == 200  # nosec B101
    assert completed.headers["Cache-Control"] == "no-store"  # nosec B101
    assert completed.json() == {  # nosec B101
        "id": created.json()["id"],
        "title": "Confirm the supply order",
        "completed": True,
    }
    assert after_completion.json() == [completed.json()]  # nosec B101
    assert fresh_session.json() == [completed.json()]  # nosec B101


# feature_id=FEAT-001 run_id=a9a6b88af3c94333bd312aeaadb1d69f
# task_id=TASK-004 AC-011 verifies repeated completion changes no other tasks.
def test_repeated_completion_is_safe_and_does_not_touch_other_tasks(client):
    make_account()
    assert sign_in(client).status_code == 204  # nosec B101
    first = create_task(client, "First task").json()
    second = create_task(client, "Second task").json()

    first_completion = complete_task(client, first["id"])
    repeated_completion = complete_task(client, first["id"])
    listed = client.get("/api/tasks")

    assert first_completion.status_code == 200  # nosec B101
    assert repeated_completion.status_code == 200  # nosec B101
    assert repeated_completion.json() == first_completion.json()  # nosec B101
    assert listed.json() == [  # nosec B101
        {"id": second["id"], "title": "Second task", "completed": False},
        {"id": first["id"], "title": "First task", "completed": True},
    ]

    factory = get_session_factory()
    with factory() as db:
        stored_count = db.scalar(select(func.count()).select_from(Task))
    assert stored_count == 2  # nosec B101


# feature_id=FEAT-001 run_id=a9a6b88af3c94333bd312aeaadb1d69f
# task_id=TASK-004 AC-010 verifies denied completion writes leave data unchanged.
def test_signed_out_and_cross_site_completion_are_denied_without_changes(client):
    make_account()

    signed_out_create = create_task(client, "No session")
    signed_out_complete = complete_task(client, "missing-task-id")
    assert sign_in(client).status_code == 204  # nosec B101
    created = create_task(client, "Owned task").json()
    cross_site = client.put(
        f"/api/tasks/{created['id']}/completion",
        headers={"Origin": "http://evil.example"},
    )

    assert signed_out_create.status_code == 401  # nosec B101
    assert signed_out_complete.status_code == 401  # nosec B101
    assert cross_site.status_code == 403  # nosec B101
    assert client.get("/api/tasks").json() == [created]  # nosec B101


# feature_id=FEAT-001 run_id=a9a6b88af3c94333bd312aeaadb1d69f
# task_id=TASK-004 AC-010 verifies owner isolation in both directions.
def test_completion_is_isolated_between_two_employee_accounts(client):
    first_account = make_account(
        email="one@example.com",
        password=ACCOUNT_ONE_CREDENTIAL,
    )
    second_account = make_account(
        email="two@example.com",
        password=ACCOUNT_TWO_CREDENTIAL,
    )
    factory = get_session_factory()
    with factory() as db:
        db.add(Task(owner_account_id=first_account.id, title="First private task"))
        db.add(Task(owner_account_id=second_account.id, title="Second private task"))
        db.commit()

    assert sign_in(  # nosec B101
        client,
        email="one@example.com",
        password=ACCOUNT_ONE_CREDENTIAL,
    ).status_code == 204
    first_task = client.get("/api/tasks").json()[0]
    assert sign_out(client).status_code == 204  # nosec B101

    assert sign_in(  # nosec B101
        client,
        email="two@example.com",
        password=ACCOUNT_TWO_CREDENTIAL,
    ).status_code == 204
    second_task = client.get("/api/tasks").json()[0]
    foreign_from_second = complete_task(client, first_task["id"])
    missing_from_second = complete_task(client, "00000000-0000-0000-0000-000000000000")
    second_own = complete_task(client, second_task["id"])
    assert sign_out(client).status_code == 204  # nosec B101

    assert sign_in(  # nosec B101
        client,
        email="one@example.com",
        password=ACCOUNT_ONE_CREDENTIAL,
    ).status_code == 204
    foreign_from_first = complete_task(client, second_task["id"])
    first_own = complete_task(client, first_task["id"])

    assert foreign_from_second.status_code == 404  # nosec B101
    assert missing_from_second.status_code == 404  # nosec B101
    assert foreign_from_second.json() == missing_from_second.json()  # nosec B101
    assert foreign_from_first.status_code == 404  # nosec B101
    assert second_own.json()["completed"] is True  # nosec B101
    assert first_own.json()["completed"] is True  # nosec B101

    rows = task_rows()
    assert [(row.title, row.completed) for row in rows] == [  # nosec B101
        ("First private task", True),
        ("Second private task", True),
    ]
