import uuid

from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.errors import ConflictError, GatewayError, NotFoundError
from app.gateways.juntosefaz import JuntosSeFazGateway
from app.models import Payment, PaymentEvent, PaymentStatus, User
from app.repositories import payments
from app.services import service_orders


def change_status(
    payment: Payment,
    new_status: PaymentStatus,
    source: str,
    event_id: str | None = None,
) -> None:
    """Muda o estado e registra no histórico."""
    if payment.status != PaymentStatus.PENDING:
        raise ConflictError("O pagamento já está em estado final")
    payment.events.append(
        PaymentEvent(
            from_status=payment.status,
            to_status=new_status,
            source=source,
            event_id=event_id,
        )
    )
    payment.status = new_status


def create(
    session: Session,
    gateway: JuntosSeFazGateway,
    owner: User,
    order_id: uuid.UUID,
) -> Payment:
    order = service_orders.get(session, owner, order_id)
    payment = Payment(
        service_order_id=order.id,
        amount=order.amount,
        status=PaymentStatus.PENDING,
    )
    payment.events.append(PaymentEvent(to_status=PaymentStatus.PENDING, source="api"))
    payments.add(session, payment)
    try:
        # Grava antes de chamar o gateway: reserva a ordem e não perde o registro.
        session.commit()
    except IntegrityError as error:
        session.rollback()
        raise ConflictError("A ordem já tem um pagamento ativo ou pago") from error

    try:
        charge = gateway.create_pix(payment.amount, str(payment.id))
    except GatewayError as error:
        change_status(payment, PaymentStatus.FAILED, source="gateway")
        payment.error_message = error.detail
        session.commit()
        raise

    payment.gateway_id = charge.id
    payment.pix_code = charge.pix_code
    if charge.status != PaymentStatus.PENDING:
        change_status(payment, charge.status, source="gateway")
    session.commit()
    return payment


def get(session: Session, owner: User, payment_id: uuid.UUID) -> Payment:
    payment = payments.get_for_owner(session, payment_id, owner.id)
    if payment is None:
        raise NotFoundError("Pagamento não encontrado")
    return payment