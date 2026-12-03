import uuid

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models import Payment, PaymentStatus, ServiceOrder


def add(session: Session, payment: Payment) -> None:
    session.add(payment)


def _owned_by(owner_id: uuid.UUID):
    return (
        select(Payment)
        .join(ServiceOrder, ServiceOrder.id == Payment.service_order_id)
        .where(ServiceOrder.owner_id == owner_id)
    )


def get_for_owner(
    session: Session, payment_id: uuid.UUID, owner_id: uuid.UUID
) -> Payment | None:
    return session.scalar(_owned_by(owner_id).where(Payment.id == payment_id))


def list_for_owner(
    session: Session,
    owner_id: uuid.UUID,
    status: PaymentStatus | None,
    service_order_id: uuid.UUID | None,
    limit: int,
    offset: int,
) -> tuple[list[Payment], int]:
    query = _owned_by(owner_id)
    if status:
        query = query.where(Payment.status == status)
    if service_order_id:
        query = query.where(Payment.service_order_id == service_order_id)
    total = session.scalar(select(func.count()).select_from(query.subquery()))
    page = query.order_by(Payment.created_at.desc(), Payment.id)
    return list(session.scalars(page.limit(limit).offset(offset))), total or 0