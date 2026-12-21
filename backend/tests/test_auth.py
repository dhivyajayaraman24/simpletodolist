from datetime import timedelta

from sqlalchemy import select

from api.accounts import reset_password
from api.auth import GENERIC_SIGN_IN_ERROR, SESSION_COOKIE, token_digest
from api.db import Account, SessionRecord, get_session_factory, utc_now
from tests.conftest import make_account, sign_in


def response_detail(response):
    return response.json()["detail"]


# feature_id=FEAT-001 run_id=a9a6b88af3c94333bd312aeaadb1d69f
# task_id=TASK-001 AC-002 verifies provisioned employee sign-in succeeds.
def test_provisioned_employee_can_sign_in(client):
    make_account()

    response = sign_in(client)

    assert response.status_code == 204
    assert SESSION_COOKIE in response.cookies


# feature_id=FEAT-001 run_id=a9a6b88af3c94333bd312aeaadb1d69f
# task_id=TASK-001 AC-002 verifies unknown email and wrong password match.
def test_invalid_credentials_share_generic_message(client):
    make_account()

    wrong_password = sign_in(client, password="wrong")
    unknown_email = sign_in(client, email="missing@example.com")

    assert wrong_password.status_code == 401
    assert unknown_email.status_code == 401
    assert response_detail(wrong_password) == GENERIC_SIGN_IN_ERROR
    assert response_detail(unknown_email) == GENERIC_SIGN_IN_ERROR


# feature_id=FEAT-001 run_id=a9a6b88af3c94333bd312aeaadb1d69f
# task_id=TASK-001 AC-003 verifies sign-out is a signed-out-safe no-op.
def test_sign_out_succeeds_with_or_without_session(client):
    make_account()

    signed_in = sign_in(client)
    with_session = client.delete(
        "/api/session",
        headers={"Origin": "http://testserver"},
    )
    without_session = client.delete(
        "/api/session",
        headers={"Origin": "http://testserver"},
    )

    assert signed_in.status_code == 204
    assert with_session.status_code == 204
    assert without_session.status_code == 204


# feature_id=FEAT-001 run_id=a9a6b88af3c94333bd312aeaadb1d69f
# task_id=TASK-001 AC-003 verifies password reset revokes sessions.
def test_reset_revokes_existing_sessions(client):
    make_account()
    assert sign_in(client).status_code == 204

    reset_password(
        email="employee@example.com",
        password="New Password 42",
        operator="test",
    )

    response = client.get("/api/tasks")
    assert response.status_code == 401


def test_session_expiry_is_fixed_and_does_not_slide(client):
    make_account()
    assert sign_in(client).status_code == 204
    factory = get_session_factory()

    with factory() as db:
        session = db.scalar(select(SessionRecord))
        original_expiry = session.expires_at
        assert session.expires_at - session.created_at == timedelta(seconds=28800)

    assert client.get("/api/tasks").status_code == 200

    with factory() as db:
        session = db.scalar(select(SessionRecord))
        assert session.expires_at == original_expiry


def test_expired_revoked_and_inactive_sessions_are_denied(client):
    make_account()
    assert sign_in(client).status_code == 204
    factory = get_session_factory()

    with factory() as db:
        session = db.scalar(select(SessionRecord))
        session.expires_at = utc_now() - timedelta(seconds=1)
        db.commit()
    assert client.get("/api/tasks").status_code == 401

    assert sign_in(client).status_code == 204
    with factory() as db:
        token = client.cookies.get(SESSION_COOKIE)
        session = db.scalar(
            select(SessionRecord).where(
                SessionRecord.token_digest == token_digest(token),
            ),
        )
        session.revoked_at = utc_now()
        db.commit()
    assert client.get("/api/tasks").status_code == 401

    assert sign_in(client).status_code == 204
    with factory() as db:
        account = db.scalar(select(Account))
        account.is_active = False
        db.commit()
    assert client.get("/api/tasks").status_code == 401


def test_cross_site_mutation_is_rejected(client):
    make_account()

    response = client.post(
        "/api/session",
        json={"email": "employee@example.com", "password": "Correct Horse 42"},
        headers={"Origin": "http://evil.example"},
    )

    assert response.status_code == 403
