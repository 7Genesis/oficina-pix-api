import uuid

import pytest
from fastapi.testclient import TestClient

ORDER = {
    "customer_name": "Maria Exemplo",
    "vehicle_plate": "ABC1D23",
    "description": "Troca de óleo",
    "amount": "150.00",
}


def auth_headers(client: TestClient, email: str = "dono@example.com") -> dict[str, str]:
    credentials = {"email": email, "password": "senha-segura-1"}
    client.post("/auth/register", json=credentials)
    token = client.post("/auth/login", json=credentials).json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


def test_create_and_get_order(client: TestClient) -> None:
    headers = auth_headers(client)
    created = client.post(
        "/service-orders",
        json={**ORDER, "vehicle_plate": " abc-1234 "},
        headers=headers,
    )

    assert created.status_code == 201
    assert created.json()["vehicle_plate"] == "ABC1234"
    assert "owner_id" not in created.json()
    found = client.get(f"/service-orders/{created.json()['id']}", headers=headers)
    assert found.status_code == 200
    assert found.json()["amount"] == "150.00"


@pytest.mark.parametrize(
    "changes",
    [
        {"amount": "0"},
        {"amount": "-1"},
        {"amount": "10.001"},
        {"amount": "100000000.00"},
        {"vehicle_plate": "123"},
        {"customer_name": "     "},
        {"owner_id": str(uuid.uuid4())},
    ],
)
def test_invalid_order_is_rejected(
    client: TestClient, changes: dict[str, str]
) -> None:
    response = client.post(
        "/service-orders", json={**ORDER, **changes}, headers=auth_headers(client)
    )

    assert response.status_code == 422


def test_other_user_cannot_see_order(client: TestClient) -> None:
    created = client.post("/service-orders", json=ORDER, headers=auth_headers(client))

    response = client.get(
        f"/service-orders/{created.json()['id']}",
        headers=auth_headers(client, "outro@example.com"),
    )

    assert response.status_code == 404


def test_orders_require_authentication(client: TestClient) -> None:
    assert client.post("/service-orders", json=ORDER).status_code == 401
    assert client.get(f"/service-orders/{uuid.uuid4()}").status_code == 401
