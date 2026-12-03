from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.errors import ConflictError, NotFoundError
from app.models import PaymentStatus
from app.repositories import payments
from app.schemas.webhook import PaymentWebhook, WebhookResponse
from app.services.payments import change_status


def process(session: Session, data: PaymentWebhook) -> WebhookResponse:
    payment = payments.lock(session, data.payment_id)
    if payment is None:
        raise NotFoundError("Pagamento não encontrado")

    event = payments.get_event(session, data.event_id)
    if event:
        if event.payment_id != payment.id or event.to_status != data.status:
            raise ConflictError("event_id já usado com outro conteúdo")
        # Reenvio do mesmo evento: responde sem alterar nada.
        return WebhookResponse(
            payment_id=payment.id, status=payment.status, duplicate=True
        )

    change_status(
        payment, PaymentStatus(data.status), source="webhook", event_id=data.event_id
    )
    try:
        session.commit()
    except IntegrityError as error:
        session.rollback()
        raise ConflictError("event_id já usado com outro conteúdo") from error
    return WebhookResponse(payment_id=payment.id, status=payment.status, duplicate=False)
