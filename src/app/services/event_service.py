"""Event management and search business logic."""

from datetime import UTC, datetime
from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.exceptions import ConflictError, NotFoundError
from app.models.event import Event
from app.schemas.event import EventCreateRequest, EventUpdateRequest


def _normalize_code(event_code: str) -> str:
    return event_code.strip()


def get_event_or_404(db: Session, event_id: int) -> Event:
    """Fetch an event by ID or raise NotFoundError."""
    event = db.get(Event, event_id)
    if event is None:
        raise NotFoundError(f"Event {event_id} was not found.")
    return event


def create_event(db: Session, payload: EventCreateRequest) -> Event:
    """Create a new event while enforcing unique event_code."""
    code = _normalize_code(payload.event_code)
    existing = db.scalar(select(Event).where(Event.event_code == code))
    if existing is not None:
        raise ConflictError(f"Event code '{code}' already exists.")

    event = Event(
        event_code=code,
        name=payload.name,
        venue=payload.venue,
        category=payload.category,
        event_datetime=payload.event_datetime,
        ticket_price=payload.ticket_price,
        seats_available=payload.seats_available,
    )
    db.add(event)
    db.commit()
    db.refresh(event)
    return event


def list_upcoming_events(db: Session, include_past: bool = False) -> list[Event]:
    """Return upcoming events ordered chronologically."""
    stmt = select(Event)
    if not include_past:
        stmt = stmt.where(Event.event_datetime > datetime.now(UTC))
    stmt = stmt.order_by(Event.event_datetime.asc(), Event.id.asc())
    return list(db.scalars(stmt).all())


def search_events(
    db: Session,
    *,
    name: str | None = None,
    venue: str | None = None,
    category: str | None = None,
    start_date: datetime | None = None,
    end_date: datetime | None = None,
    min_price: Decimal | None = None,
    max_price: Decimal | None = None,
    include_past: bool = False,
) -> list[Event]:
    """Search events by name, venue, category, date range, and price range."""
    stmt = select(Event)
    if not include_past:
        stmt = stmt.where(Event.event_datetime > datetime.now(UTC))
    if name:
        stmt = stmt.where(Event.name.ilike(f"%{name.strip()}%"))
    if venue:
        stmt = stmt.where(Event.venue.ilike(f"%{venue.strip()}%"))
    if category:
        stmt = stmt.where(Event.category.ilike(category.strip()))
    if start_date is not None:
        start_utc = start_date.replace(tzinfo=UTC) if start_date.tzinfo is None else start_date
        stmt = stmt.where(Event.event_datetime >= start_utc)
    if end_date is not None:
        end_utc = end_date.replace(tzinfo=UTC) if end_date.tzinfo is None else end_date
        stmt = stmt.where(Event.event_datetime <= end_utc)
    if min_price is not None:
        stmt = stmt.where(Event.ticket_price >= min_price)
    if max_price is not None:
        stmt = stmt.where(Event.ticket_price <= max_price)

    stmt = stmt.order_by(Event.event_datetime.asc(), Event.id.asc())
    return list(db.scalars(stmt).all())


def update_event(db: Session, event_id: int, payload: EventUpdateRequest) -> Event:
    """Update an existing event while enforcing unique event_code."""
    event = get_event_or_404(db, event_id)
    updates = payload.model_dump(exclude_unset=True)

    if "event_code" in updates:
        new_code = _normalize_code(updates["event_code"])
        collision = db.scalar(
            select(Event).where(Event.event_code == new_code, Event.id != event_id)
        )
        if collision is not None:
            raise ConflictError(f"Event code '{new_code}' already exists.")
        updates["event_code"] = new_code

    for field, value in updates.items():
        setattr(event, field, value)

    db.commit()
    db.refresh(event)
    return event


def delete_event(db: Session, event_id: int) -> None:
    """Delete an event by ID."""
    event = get_event_or_404(db, event_id)
    db.delete(event)
    db.commit()


def add_seats_to_event(db: Session, event_id: int, seats: int) -> Event:
    """Atomically increment available seats for an event."""
    event = db.scalar(select(Event).where(Event.id == event_id).with_for_update())
    if event is None:
        raise NotFoundError(f"Event {event_id} was not found.")
    event.seats_available += seats
    db.commit()
    db.refresh(event)
    return event
