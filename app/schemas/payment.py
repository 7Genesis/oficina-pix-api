import uuid
from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel, ConfigDict

from app.models import PaymentStatus


class PaymentResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    service_order_id: uuid.UUID
    amount: Decimal
    status: PaymentStatus
    pix_code: str | None
    error_message: str | None
    created_at: datetime
    updated_at: datetime


class PaymentEventResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    from_status: PaymentStatus | None
    to_status: PaymentStatus
    source: str
    created_at: datetime


class PaymentDetailResponse(PaymentResponse):
    events: list[PaymentEventResponse]


class PaymentListResponse(BaseModel):
    items: list[PaymentResponse]
    total: int
    limit: int
    offset: int