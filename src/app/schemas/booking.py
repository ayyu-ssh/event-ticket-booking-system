"""Pydantic schemas for ticket booking and cancellation endpoints."""

from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field, StrictInt

from app.models.booking import BookingStatus
from app.schemas.event import MoneyFloat


class BookTicketsRequest(BaseModel):
    """Payload for booking tickets to an event."""

    tickets: StrictInt = Field(ge=1)


class BookingEventSummary(BaseModel):
    """Compact event details embedded in booking responses."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    event_code: str
    name: str
    venue: str
    category: str
    event_datetime: datetime
    ticket_price: MoneyFloat


class BookingResponse(BaseModel):
    """Serialized booking record."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    user_id: int
    event_id: int
    tickets: int
    total_price: MoneyFloat
    booked_at: datetime
    status: BookingStatus
    event: BookingEventSummary
