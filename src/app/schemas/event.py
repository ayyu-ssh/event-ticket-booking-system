"""Pydantic schemas for event management and search endpoints."""

from datetime import UTC, datetime
from decimal import Decimal
from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field, PlainSerializer, StrictInt, field_validator

MoneyFloat = Annotated[
    Decimal,
    PlainSerializer(lambda value: float(value), return_type=float, when_used="json"),
]


def _ensure_utc(value: datetime) -> datetime:
    if value.tzinfo is None:
        return value.replace(tzinfo=UTC)
    return value.astimezone(UTC)


def _strip_required(value: str) -> str:
    cleaned = value.strip()
    if not cleaned:
        raise ValueError("Field cannot be blank.")
    return cleaned


class EventCreateRequest(BaseModel):
    """Payload for creating a new event."""

    event_code: str = Field(min_length=1, max_length=64)
    name: str = Field(min_length=1, max_length=200)
    venue: str = Field(min_length=1, max_length=200)
    category: str = Field(min_length=1, max_length=64)
    event_datetime: datetime
    ticket_price: Decimal = Field(ge=Decimal("0.00"), decimal_places=2)
    seats_available: StrictInt = Field(ge=0)

    @field_validator("event_code", "name", "venue", "category")
    @classmethod
    def validate_non_blank(cls, value: str) -> str:
        return _strip_required(value)

    @field_validator("category")
    @classmethod
    def normalize_category(cls, value: str) -> str:
        return value.lower()

    @field_validator("event_datetime")
    @classmethod
    def normalize_datetime(cls, value: datetime) -> datetime:
        return _ensure_utc(value)


class EventUpdateRequest(BaseModel):
    """Payload for updating an existing event."""

    event_code: str | None = Field(default=None, min_length=1, max_length=64)
    name: str | None = Field(default=None, min_length=1, max_length=200)
    venue: str | None = Field(default=None, min_length=1, max_length=200)
    category: str | None = Field(default=None, min_length=1, max_length=64)
    event_datetime: datetime | None = None
    ticket_price: Decimal | None = Field(default=None, ge=Decimal("0.00"), decimal_places=2)
    seats_available: StrictInt | None = Field(default=None, ge=0)

    @field_validator("event_code", "name", "venue", "category")
    @classmethod
    def validate_optional_non_blank(cls, value: str | None) -> str | None:
        if value is None:
            return None
        return _strip_required(value)

    @field_validator("category")
    @classmethod
    def normalize_optional_category(cls, value: str | None) -> str | None:
        return value.lower() if value is not None else None

    @field_validator("event_datetime")
    @classmethod
    def normalize_optional_datetime(cls, value: datetime | None) -> datetime | None:
        return _ensure_utc(value) if value is not None else None


class AddSeatsRequest(BaseModel):
    """Payload for adding seats to an event."""

    seats: StrictInt = Field(ge=1)


class EventResponse(BaseModel):
    """Serialized event representation."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    event_code: str
    name: str
    venue: str
    category: str
    event_datetime: datetime
    ticket_price: MoneyFloat
    seats_available: int
    created_at: datetime
    updated_at: datetime
