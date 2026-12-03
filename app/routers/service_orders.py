import uuid

from fastapi import APIRouter, status

from app.routers.deps import CurrentUser, DbSession
from app.schemas.error import ErrorResponse
from app.schemas.service_order import ServiceOrderCreate, ServiceOrderResponse
from app.services import service_orders

router = APIRouter(
    prefix="/service-orders",
    tags=["service-orders"],
    responses={401: {"model": ErrorResponse, "description": "Não autenticado"}},
)


@router.post(
    "",
    response_model=ServiceOrderResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Cria uma ordem de serviço",
)
def create(data: ServiceOrderCreate, user: CurrentUser, session: DbSession):
    return service_orders.create(session, user, data)


@router.get(
    "/{order_id}",
    response_model=ServiceOrderResponse,
    summary="Consulta uma ordem de serviço",
    responses={404: {"model": ErrorResponse, "description": "Não encontrada"}},
)
def get(order_id: uuid.UUID, user: CurrentUser, session: DbSession):
    return service_orders.get(session, user, order_id)