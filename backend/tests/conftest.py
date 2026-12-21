from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from api import db as database
from api.accounts import provision_account
from api.main import app

TEST_ACCOUNT_CREDENTIAL = "Correct Horse 42"  # nosec B105


@pytest.fixture()
def client(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> TestClient:
    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{tmp_path / 'test.sqlite3'}")
    monkeypatch.delenv("APP_ENV", raising=False)
    monkeypatch.delenv("ENVIRONMENT", raising=False)
    database.reset_engine_cache()
    database.create_schema()

    with TestClient(app) as test_client:
        yield test_client

    database.reset_engine_cache()


def make_account(
    email: str = "employee@example.com",
    password: str = TEST_ACCOUNT_CREDENTIAL,
    role: str = "employee",
):
    return provision_account(email=email, password=password, role=role, operator="test")


def sign_in(
    client: TestClient,
    email: str = "employee@example.com",
    password: str = TEST_ACCOUNT_CREDENTIAL,
):
    return client.post(
        "/api/session",
        json={"email": email, "password": password},
        headers={"Origin": "http://testserver"},
    )
