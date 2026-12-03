import uuid
from typing import Annotated

from fastapi import APIRouter, Query, status

from app.models import PaymentStatus
from app.repositories import payments as repository
from app.routers.deps import CurrentUser, DbSession, Gateway
from app.schemas.error import ErrorResponse
from app.schemas.payment import (
    PaymentDetailResponse,
    PaymentListResponse,
    PaymentResponse,
)
from app.services import payments

router = APIRouter(
    tags=["payments"],
    responses={401: {"model": ErrorResponse, "description": "Não autenticado"}},
)

NOT_FOUND = {404: {"model": ErrorResponse, "description": "Não encontrado"}}


@router.post(
    "/service-orders/{order_id}/payments",
    response_model=PaymentResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Gera uma cobrança Pix para a ordem de serviço",
    responses={
        **NOT_FOUND,
        409: {"model": ErrorResponse, "description": "Já há pagamento ativo"},
        502: {"model": ErrorResponse, "description": "Falha no gateway"},
        504: {"model": ErrorResponse, "description": "Gateway sem resposta"},
    },
)
def create(order_id: uuid.UUID, user: CurrentUser, session: DbSession, gateway: Gateway):
    return payments.create(session, gateway, user, order_id)


@router.get(
    "/payments",
    response_model=PaymentListResponse,
    summary="Lista pagamentos com filtros",
)
def list_payments(
    user: CurrentUser,
    session: DbSession,
    status_filter: Annotated[PaymentStatus | None, Query(alias="status")] = None,
    service_order_id: uuid.UUID | None = None,
    limit: Annotated[int, Query(ge=1, le=100)] = 20,
    offset: Annotated[int, Query(ge=0)] = 0,
):
    items, total = repository.list_for_owner(
        session, user.id, status_filter, service_order_id, limit, offset
    )
    return {"items": items, "total": total, "limit": limit, "offset": offset}


@router.get(
    "/payments/{payment_id}",
    response_model=PaymentDetailResponse,
    summary="Consulta um pagamento e seu histórico",
    responses=NOT_FOUND,
)
def get(payment_id: uuid.UUID, user: CurrentUser, session: DbSession):
    return payments.get(session, user, payment_id)