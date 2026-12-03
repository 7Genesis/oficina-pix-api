import uuid

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import ServiceOrder


def add(session: Session, order: ServiceOrder) -> None:
    session.add(order)


def get_for_owner(
    session: Session, order_id: uuid.UUID, owner_id: uuid.UUID
) -> ServiceOrder | None:
    return session.scalar(
        select(ServiceOrder).where(
            ServiceOrder.id == order_id, ServiceOrder.owner_id == owner_id
        )
    )