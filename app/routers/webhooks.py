from typing import Annotated

from fastapi import APIRouter, Depends, Header, Request

from app.core.errors import UnauthorizedError
from app.core.security import verify_webhook_signature
from app.routers.deps import DbSession
from app.schemas.error import ErrorResponse
from app.schemas.webhook import PaymentWebhook, WebhookResponse
from app.services import webhooks

router = APIRouter(prefix="/webhooks", tags=["webhooks"])


async def check_signature(
    request: Request,
    x_signature: Annotated[
        str | None, Header(description="sha256=<HMAC do corpo>")
    ] = None,
) -> None:
    body = await request.body()
    if not x_signature or not verify_webhook_signature(body, x_signature):
        raise UnauthorizedError("Assinatura inválida")


@router.post(
    "/payments",
    response_model=WebhookResponse,
    summary="Recebe a mudança de estado de um pagamento",
    dependencies=[Depends(check_signature)],
    responses={
        401: {"model": ErrorResponse, "description": "Assinatura inválida"},
        404: {"model": ErrorResponse, "description": "Pagamento não encontrado"},
        409: {"model": ErrorResponse, "description": "Conflito de estado ou evento"},
    },
)
def receive(data: PaymentWebhook, session: DbSession):
    return webhooks.process(session, data)
