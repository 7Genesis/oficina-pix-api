import uuid
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from app.models import PaymentStatus


class PaymentWebhook(BaseModel):
    model_config = ConfigDict(extra="forbid")

    event_id: str = Field(min_length=1, max_length=80, examples=["evt-001"])
    payment_id: uuid.UUID
    status: Literal["approved", "declined", "failed"] = Field(examples=["approved"])


class WebhookResponse(BaseModel):
    payment_id: uuid.UUID
    status: PaymentStatus
    duplicate: bool
