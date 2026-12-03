import logging
from decimal import Decimal

import httpx
from pydantic import BaseModel, Field, ValidationError

from app.core.errors import GatewayError, GatewayTimeoutError
from app.models import PaymentStatus

logger = logging.getLogger(__name__)


class PixCharge(BaseModel):
    """Campos da resposta do gateway que usamos."""

    id: str = Field(max_length=80)
    status: PaymentStatus
    pix_code: str = Field(max_length=500)


class JuntosSeFazGateway:
    def __init__(
        self,
        base_url: str,
        token: str,
        timeout: float,
        transport: httpx.BaseTransport | None = None,
    ) -> None:
        self._options = {
            "base_url": base_url,
            "headers": {"Authorization": f"Bearer {token}"},
            "timeout": timeout,
            "transport": transport,
        }

    def create_pix(self, amount: Decimal, reference: str) -> PixCharge:
        body = {
            "amount": float(amount),
            "currency": "BRL",
            "method": "pix",
            "reference": reference,
        }
        try:
            with httpx.Client(**self._options) as client:
                response = client.post("/pix", json=body)
        except httpx.TimeoutException as error:
            logger.warning("gateway timeout reference=%s", reference)
            raise GatewayTimeoutError("O gateway não respondeu a tempo") from error
        except httpx.HTTPError as error:
            logger.warning("gateway unreachable reference=%s", reference)
            raise GatewayError("Falha de comunicação com o gateway") from error

        if response.status_code != 201:
            logger.warning(
                "gateway status=%s reference=%s", response.status_code, reference
            )
            raise GatewayError("O gateway recusou a requisição")
        try:
            return PixCharge.model_validate(response.json())
        except (ValueError, ValidationError) as error:
            logger.warning("gateway invalid response reference=%s", reference)
            raise GatewayError("Resposta inválida do gateway") from error