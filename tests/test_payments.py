import uuid

import httpx
import pytest
from fastapi.testclient import TestClient

from app.gateways.juntosefaz import JuntosSeFazGateway
from app.main import app
from app.routers.deps import get_gateway
from tests.test_service_orders import ORDER, auth_headers


def use_gateway(status_code: int = 201, status: str = "pending") -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        body = {"id": "pix_1", "status": status, "pix_code": "SIMULATED_PIX"}
        return httpx.Response(status_code, json=body)

    app.dependency_overrides[get_gateway] = lambda: JuntosSeFazGateway(
        "https://gateway.test", "token", 1.0, transport=httpx.MockTransport(handler)
    )


def new_order(client: TestClient, headers: dict[str, str]) -> str:
    return client.post("/service-orders", json=ORDER, headers=headers).json()["id"]


def pay(client: TestClient, order_id: str, headers: dict[str, str]):
    return client.post(f"/service-orders/{order_id}/payments", headers=headers)


def test_creates_pending_payment_with_history(client: TestClient) -> None:
    use_gateway()
    headers = auth_headers(client)

    created = pay(client, new_order(client, headers), headers)

    assert created.status_code == 201
    assert created.json()["status"] == "pending"
    assert created.json()["amount"] == "150.00"
    assert created.json()["pix_code"] == "SIMULATED_PIX"
    detail = client.get(f"/payments/{created.json()['id']}", headers=headers)
    assert [e["to_status"] for e in detail.json()["events"]] == ["pending"]


@pytest.mark.parametrize("status", ["pending", "approved"])
def test_second_charge_is_blocked(client: TestClient, status: str) -> None:
    use_gateway(status=status)
    headers = auth_headers(client)
    order_id = new_order(client, headers)
    pay(client, order_id, headers)

    assert pay(client, order_id, headers).status_code == 409


def test_gateway_failure_is_saved_and_allows_retry(client: TestClient) -> None:
    use_gateway(status_code=500)
    headers = auth_headers(client)
    order_id = new_order(client, headers)

    assert pay(client, order_id, headers).status_code == 502

    saved = client.get("/payments?status=failed", headers=headers).json()
    assert saved["total"] == 1
    assert saved["items"][0]["error_message"]
    use_gateway()
    assert pay(client, order_id, headers).status_code == 201


def test_list_filters_and_pagination(client: TestClient) -> None:
    use_gateway()
    headers = auth_headers(client)
    first = new_order(client, headers)
    pay(client, first, headers)
    pay(client, new_order(client, headers), headers)

    page = client.get("/payments?limit=1", headers=headers).json()
    assert (page["total"], len(page["items"])) == (2, 1)
    by_order = client.get(f"/payments?service_order_id={first}", headers=headers)
    assert by_order.json()["total"] == 1
    assert client.get("/payments?status=approved", headers=headers).json()["total"] == 0
    assert client.get("/payments?status=x", headers=headers).status_code == 422
    assert client.get("/payments?limit=101", headers=headers).status_code == 422


def test_other_user_cannot_access(client: TestClient) -> None:
    use_gateway()
    owner = auth_headers(client)
    order_id = new_order(client, owner)
    payment_id = pay(client, order_id, owner).json()["id"]
    other = auth_headers(client, "outro@example.com")

    assert pay(client, order_id, other).status_code == 404
    assert client.get(f"/payments/{payment_id}", headers=other).status_code == 404
    assert client.get("/payments", headers=other).json()["total"] == 0


def test_requires_authentication(client: TestClient) -> None:
    assert client.get("/payments").status_code == 401
    assert pay(client, str(uuid.uuid4()), {}).status_code == 401
