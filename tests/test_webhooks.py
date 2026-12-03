import json
import uuid

import pytest
from fastapi.testclient import TestClient

from app.core.security import sign_webhook
from tests.test_payments import new_order, pay, use_gateway
from tests.test_service_orders import auth_headers


def new_payment(client: TestClient) -> tuple[str, dict[str, str]]:
    use_gateway()
    headers = auth_headers(client)
    payment = pay(client, new_order(client, headers), headers).json()
    return payment["id"], headers


def send(client: TestClient, signature: str | None = None, **changes: str):
    event = {"event_id": "evt-1", "status": "approved", **changes}
    body = json.dumps(event).encode()
    headers = {"Content-Type": "application/json"}
    headers["X-Signature"] = sign_webhook(body) if signature is None else signature
    return client.post("/webhooks/payments", content=body, headers=headers)


@pytest.mark.parametrize("status", ["approved", "declined", "failed"])
def test_webhook_changes_status_and_history(client: TestClient, status: str) -> None:
    payment_id, headers = new_payment(client)

    response = send(client, payment_id=payment_id, status=status)

    assert response.status_code == 200
    assert response.json()["duplicate"] is False
    detail = client.get(f"/payments/{payment_id}", headers=headers).json()
    assert detail["status"] == status
    assert [e["source"] for e in detail["events"]] == ["api", "webhook"]


def test_repeated_event_has_no_effect(client: TestClient) -> None:
    payment_id, headers = new_payment(client)
    send(client, payment_id=payment_id)

    response = send(client, payment_id=payment_id)

    assert response.status_code == 200
    assert response.json()["duplicate"] is True
    detail = client.get(f"/payments/{payment_id}", headers=headers).json()
    assert len(detail["events"]) == 2


@pytest.mark.parametrize(
    "changes",
    [{"status": "declined"}, {"event_id": "evt-2", "status": "declined"}],
    ids=["mesmo-evento-outro-status", "estado-final"],
)
def test_final_status_does_not_change(
    client: TestClient, changes: dict[str, str]
) -> None:
    payment_id, _ = new_payment(client)
    send(client, payment_id=payment_id)

    assert send(client, payment_id=payment_id, **changes).status_code == 409


@pytest.mark.parametrize("signature", ["", "sha256=errada", "sha256=çã"])
def test_invalid_signature_is_rejected(client: TestClient, signature: str) -> None:
    payment_id, headers = new_payment(client)

    response = send(client, signature=signature.encode(), payment_id=payment_id)

    assert response.status_code == 401
    detail = client.get(f"/payments/{payment_id}", headers=headers).json()
    assert detail["status"] == "pending"


def test_unknown_payment(client: TestClient) -> None:
    assert send(client, payment_id=str(uuid.uuid4())).status_code == 404


def test_pending_is_not_accepted(client: TestClient) -> None:
    payment_id, _ = new_payment(client)

    assert send(client, payment_id=payment_id, status="pending").status_code == 422
