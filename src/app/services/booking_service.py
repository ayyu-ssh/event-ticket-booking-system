"""Ticket booking and cancellation business logic."""

from datetime import UTC, datetime
from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from app.core.exceptions import (
    AuthorizationError,
    ConflictError,
    NotFoundError,
    ValidationError,
)
from app.models.booking import Booking, BookingStatus
from app.models.event import Event


def _is_past_or_started(event_datetime: datetime) -> bool:
    event_utc = (
        event_datetime.replace(tzinfo=UTC)
        if event_datetime.tzinfo is None
        else event_datetime.astimezone(UTC)
    )
    return event_utc <= datetime.now(UTC)


def book_tickets(db: Session, *, user_id: int, event_id: int, tickets: int) -> Booking:
    """Book tickets for an upcoming event with row-level locking."""
    event = db.scalar(select(Event).where(Event.id == event_id).with_for_update())
    if event is None:
        raise NotFoundError(f"Event {event_id} was not found.")

    if _is_past_or_started(event.event_datetime):
        raise ValidationError("Past events cannot be booked.")

    if tickets < 1:
        raise ValidationError("Number of tickets must be at least 1.")

    if tickets > event.seats_available:
        raise ValidationError(
            f"Only {event.seats_available} seat(s) available for this event."
        )

    total_price = (event.ticket_price * Decimal(tickets)).quantize(Decimal("0.01"))
    event.seats_available -= tickets

    booking = Booking(
        user_id=user_id,
        event_id=event.id,
        tickets=tickets,
        total_price=total_price,
        status=BookingStatus.CONFIRMED,
    )
    db.add(booking)
    db.commit()
    db.refresh(booking)
    booking.event = event
    return booking


def list_user_bookings(db: Session, user_id: int) -> list[Booking]:
    """Return all bookings made by the given user, newest first."""
    stmt = (
        select(Booking)
        .options(joinedload(Booking.event))
        .where(Booking.user_id == user_id)
        .order_by(Booking.booked_at.desc(), Booking.id.desc())
    )
    return list(db.scalars(stmt).all())


def cancel_booking(db: Session, *, user_id: int, booking_id: int) -> Booking:
    """Cancel a confirmed booking owned by the user before the event starts."""
    booking = db.scalar(
        select(Booking).where(Booking.id == booking_id).with_for_update()
    )
    if booking is None:
        raise NotFoundError(f"Booking {booking_id} was not found.")

    if booking.user_id != user_id:
        raise AuthorizationError("You can only cancel your own bookings.")

    if booking.status == BookingStatus.CANCELLED:
        raise ConflictError("Booking has already been cancelled.")

    event = db.scalar(
        select(Event).where(Event.id == booking.event_id).with_for_update()
    )
    if event is None:
        raise NotFoundError(f"Event {booking.event_id} was not found.")

    if _is_past_or_started(event.event_datetime):
        raise ValidationError("Cannot cancel a booking after the event has started.")

    booking.status = BookingStatus.CANCELLED
    event.seats_available += booking.tickets
    db.commit()
    db.refresh(booking)
    booking.event = event
    return booking
