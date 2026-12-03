import uuid
from datetime import UTC, datetime, timedelta

import jwt
import pytest
from fastapi.testclient import TestClient

from app.core.security import create_access_token

CREDENTIALS = {"email": "mecanico@example.com", "password": "senha-segura-1"}


def register(client: TestClient, **changes: str):
    return client.post("/auth/register", json={**CREDENTIALS, **changes})


def bearer(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def test_register_does_not_expose_password(client: TestClient) -> None:
    response = register(client)

    assert response.status_code == 201
    assert set(response.json()) == {"id", "email", "created_at"}


def test_duplicate_email_ignores_case(client: TestClient) -> None:
    register(client)

    response = register(client, email="MECANICO@example.com")

    assert response.status_code == 409


@pytest.mark.parametrize(
    "changes",
    [{"password": "curta"}, {"password": "é" * 40}, {"email": "sem-arroba"}],
)
def test_invalid_registration_is_rejected(
    client: TestClient, changes: dict[str, str]
) -> None:
    assert register(client, **changes).status_code == 422


def test_login_token_gives_access(client: TestClient) -> None:
    register(client)
    token = client.post("/auth/login", json=CREDENTIALS).json()["access_token"]

    response = client.get("/auth/me", headers=bearer(token))

    assert response.status_code == 200
    assert response.json()["email"] == CREDENTIALS["email"]


def test_login_failures_look_the_same(client: TestClient) -> None:
    register(client)

    wrong = client.post("/auth/login", json={**CREDENTIALS, "password": "errada"})
    unknown = client.post(
        "/auth/login", json={**CREDENTIALS, "email": "outro@example.com"}
    )

    assert wrong.status_code == unknown.status_code == 401
    assert wrong.json() == unknown.json()


def forged_token(secret: str, minutes: int) -> str:
    expires = datetime.now(UTC) + timedelta(minutes=minutes)
    return jwt.encode({"sub": str(uuid.uuid4()), "exp": expires}, secret, "HS256")


@pytest.mark.parametrize(
    "headers",
    [
        {},
        bearer("lixo"),
        bearer(forged_token("x" * 32, 5)),
        bearer(forged_token("j" * 32, -5)),
        bearer(create_access_token(uuid.uuid4())),
    ],
    ids=["sem-token", "lixo", "outro-segredo", "expirado", "usuario-inexistente"],
)
def test_protected_route_rejects(client: TestClient, headers: dict[str, str]) -> None:
    response = client.get("/auth/me", headers=headers)

    assert response.status_code == 401
    assert response.headers["WWW-Authenticate"] == "Bearer"
