from decimal import Decimal

import pytest
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models import Payment, PaymentEvent, PaymentStatus, ServiceOrder, User


def make_order(session: Session, amount: str = "150.00") -> ServiceOrder:
    user = User(email="dono@example.com", password_hash="hash")
    session.add(user)
    session.flush()
    order = ServiceOrder(
        owner_id=user.id,
        customer_name="Cliente Teste",
        vehicle_plate="ABC1D23",
        description="Troca de óleo",
        amount=Decimal(amount),
    )
    session.add(order)
    session.flush()
    return order


def make_payment(
    session: Session, order: ServiceOrder, status: PaymentStatus
) -> Payment:
    payment = Payment(service_order_id=order.id, amount=order.amount, status=status)
    session.add(payment)
    session.flush()
    return payment


def test_new_payment_is_pending(db_session: Session) -> None:
    order = make_order(db_session)
    payment = Payment(service_order_id=order.id, amount=order.amount)
    db_session.add(payment)
    db_session.flush()

    assert payment.status == PaymentStatus.PENDING


@pytest.mark.parametrize("active", [PaymentStatus.PENDING, PaymentStatus.APPROVED])
def test_order_cannot_have_two_active_payments(
    db_session: Session, active: PaymentStatus
) -> None:
    order = make_order(db_session)
    make_payment(db_session, order, active)

    with pytest.raises(IntegrityError):
        make_payment(db_session, order, PaymentStatus.PENDING)


@pytest.mark.parametrize("final", [PaymentStatus.DECLINED, PaymentStatus.FAILED])
def test_unsuccessful_payment_allows_new_attempt(
    db_session: Session, final: PaymentStatus
) -> None:
    order = make_order(db_session)
    make_payment(db_session, order, final)

    retry = make_payment(db_session, order, PaymentStatus.PENDING)

    assert retry.id is not None


def test_amount_must_be_positive(db_session: Session) -> None:
    with pytest.raises(IntegrityError):
        make_order(db_session, amount="0")


def test_webhook_event_id_is_unique(db_session: Session) -> None:
    order = make_order(db_session)
    payment = make_payment(db_session, order, PaymentStatus.PENDING)
    event = {"payment_id": payment.id, "to_status": "approved", "source": "webhook"}
    db_session.add(PaymentEvent(event_id="evt-1", **event))
    db_session.flush()
    db_session.add(PaymentEvent(event_id="evt-1", **event))

    with pytest.raises(IntegrityError):
        db_session.flush()
