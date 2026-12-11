"""TDD tests for authentication, JWT issuance, and admin seeding."""

from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.models import User, UserRole
from app.services.auth_service import ensure_admin_user


def test_register_creates_user_and_returns_token(
    client: TestClient, db_session: Session
) -> None:
    response = client.post(
        "/api/auth/register",
        json={
            "name": "Alice Smith",
            "email": "Alice@Example.com",
            "password": "StrongPassword123!",
        },
    )
    assert response.status_code == 201
    body = response.json()
    assert body["token_type"] == "bearer"
    assert isinstance(body["access_token"], str) and len(body["access_token"]) > 20
    assert body["user"]["email"] == "alice@example.com"
    assert body["user"]["name"] == "Alice Smith"
    assert body["user"]["role"] == "user"
    assert "password_hash" not in body["user"]

    stored = db_session.scalar(select(User).where(User.email == "alice@example.com"))
    assert stored is not None
    assert stored.password_hash != "StrongPassword123!"


def test_register_duplicate_email_returns_conflict(client: TestClient) -> None:
    payload = {
        "name": "Alice",
        "email": "alice@example.com",
        "password": "StrongPassword123!",
    }
    first = client.post("/api/auth/register", json=payload)
    assert first.status_code == 201

    second = client.post(
        "/api/auth/register",
        json={
            "name": "Alice Two",
            "email": "ALICE@example.com",
            "password": "AnotherPassword123!",
        },
    )
    assert second.status_code == 409
    assert "detail" in second.json()


def test_register_rejects_short_password(client: TestClient) -> None:
    response = client.post(
        "/api/auth/register",
        json={
            "name": "Short Pass",
            "email": "short@example.com",
            "password": "123",
        },
    )
    assert response.status_code == 422


def test_login_succeeds_with_valid_credentials(client: TestClient) -> None:
    client.post(
        "/api/auth/register",
        json={
            "name": "Bob",
            "email": "bob@example.com",
            "password": "SecretPassword1!",
        },
    )

    response = client.post(
        "/api/auth/login",
        json={"email": "BOB@example.com", "password": "SecretPassword1!"},
    )
    assert response.status_code == 200
    body = response.json()
    assert body["token_type"] == "bearer"
    assert body["user"]["email"] == "bob@example.com"
    assert body["user"]["role"] == "user"


def test_login_fails_with_wrong_password(client: TestClient) -> None:
    client.post(
        "/api/auth/register",
        json={
            "name": "Bob",
            "email": "bob@example.com",
            "password": "SecretPassword1!",
        },
    )

    response = client.post(
        "/api/auth/login",
        json={"email": "bob@example.com", "password": "WrongPassword!"},
    )
    assert response.status_code == 401


def test_login_fails_for_unknown_user(client: TestClient) -> None:
    response = client.post(
        "/api/auth/login",
        json={"email": "nobody@example.com", "password": "SecretPassword1!"},
    )
    assert response.status_code == 401


def test_me_requires_valid_bearer_token(client: TestClient) -> None:
    unauth = client.get("/api/auth/me")
    assert unauth.status_code == 401

    bad_token = client.get(
        "/api/auth/me",
        headers={"Authorization": "Bearer not-a-valid-jwt"},
    )
    assert bad_token.status_code == 401

    reg = client.post(
        "/api/auth/register",
        json={
            "name": "Charlie",
            "email": "charlie@example.com",
            "password": "SecretPassword1!",
        },
    )
    token = reg.json()["access_token"]
    me_resp = client.get(
        "/api/auth/me",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert me_resp.status_code == 200
    assert me_resp.json()["email"] == "charlie@example.com"


def test_ensure_admin_user_is_idempotent(db_session: Session) -> None:
    settings = get_settings()
    admin1 = ensure_admin_user(db_session, settings)
    admin2 = ensure_admin_user(db_session, settings)

    assert admin1.id == admin2.id
    assert admin1.role == UserRole.ADMIN
    assert admin1.email == settings.admin_email.lower()
