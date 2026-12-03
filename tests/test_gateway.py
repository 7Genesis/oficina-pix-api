import json
from decimal import Decimal

import httpx
import pytest

from app.core.errors import GatewayError, GatewayTimeoutError
from app.gateways.juntosefaz import JuntosSeFazGateway

CHARGE = {"id": "pix_1", "status": "pending", "pix_code": "SIMULATED_PIX"}


def gateway(handler) -> JuntosSeFazGateway:
    return JuntosSeFazGateway(
        "https://gateway.test/api/v1",
        "token-de-teste",
        1.0,
        transport=httpx.MockTransport(handler),
    )


def test_sends_documented_request() -> None:
    seen: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen.append(request)
        return httpx.Response(201, json={**CHARGE, "extra": "ignorado"})

    charge = gateway(handler).create_pix(Decimal("39.90"), "ref-1")

    assert charge.id == "pix_1"
    assert str(seen[0].url) == "https://gateway.test/api/v1/pix"
    assert seen[0].headers["Authorization"] == "Bearer token-de-teste"
    assert json.loads(seen[0].content) == {
        "amount": 39.9,
        "currency": "BRL",
        "method": "pix",
        "reference": "ref-1",
    }


@pytest.mark.parametrize(
    "response",
    [
        httpx.Response(401, json={"error": "invalid_token"}),
        httpx.Response(422, json={"error": "invalid_amount"}),
        httpx.Response(429, text="limite"),
        httpx.Response(500),
        httpx.Response(201, text="<html>"),
        httpx.Response(201, json={"id": "pix_1"}),
        httpx.Response(201, json={**CHARGE, "status": "outro"}),
    ],
    ids=["401", "422", "429", "500", "html", "incompleta", "status-estranho"],
)
def test_bad_response_raises_gateway_error(response: httpx.Response) -> None:
    with pytest.raises(GatewayError):
        gateway(lambda request: response).create_pix(Decimal("1"), "ref")


@pytest.mark.parametrize(
    ("failure", "expected", "status_code"),
    [
        (httpx.ReadTimeout, GatewayTimeoutError, 504),
        (httpx.ConnectError, GatewayError, 502),
    ],
)
def test_network_failures(failure, expected, status_code: int) -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        raise failure("falha", request=request)

    with pytest.raises(expected) as raised:
        gateway(handler).create_pix(Decimal("1"), "ref")

    assert raised.value.status_code == status_code
