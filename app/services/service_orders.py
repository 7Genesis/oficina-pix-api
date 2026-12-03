import uuid

from sqlalchemy.orm import Session

from app.core.errors import NotFoundError
from app.models import ServiceOrder, User
from app.repositories import service_orders
from app.schemas.service_order import ServiceOrderCreate


def create(session: Session, owner: User, data: ServiceOrderCreate) -> ServiceOrder:
    order = ServiceOrder(owner_id=owner.id, **data.model_dump())
    service_orders.add(session, order)
    session.commit()
    return order


def get(session: Session, owner: User, order_id: uuid.UUID) -> ServiceOrder:
    order = service_orders.get_for_owner(session, order_id, owner.id)
    if order is None:
        raise NotFoundError("Ordem de serviço não encontrada")
    return order