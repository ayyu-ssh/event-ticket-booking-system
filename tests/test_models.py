"""TDD tests for SQLAlchemy ORM models and database constraints."""

from datetime import UTC, datetime, timedelta
from decimal import Decimal

import pytest
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models import Booking, BookingStatus, Event, User, UserRole


def test_create_user_defaults_to_standard_role(db_session: Session) -> None:
    user = User(
        name="Alice",
        email="alice@example.com",
        password_hash="hashed-secret",
    )
    db_session.add(user)
    db_session.commit()
    db_session.refresh(user)

    assert user.id is not None
    assert user.role == UserRole.USER
    assert user.created_at is not None


def test_user_email_must_be_unique(db_session: Session) -> None:
    db_session.add(
        User(name="Alice", email="dup@example.com", password_hash="hash1")
    )
    db_session.commit()

    db_session.add(
        User(name="Bob", email="dup@example.com", password_hash="hash2")
    )
    with pytest.raises(IntegrityError):
        db_session.commit()
    db_session.rollback()


def test_event_code_must_be_unique(db_session: Session) -> None:
    future = datetime.now(UTC) + timedelta(days=5)
    db_session.add(
        Event(
            event_code="CONF-2027",
            name="Tech Conf",
            venue="Main Hall",
            category="conference",
            event_datetime=future,
            ticket_price=Decimal("49.99"),
            seats_available=100,
        )
    )
    db_session.commit()

    db_session.add(
        Event(
            event_code="CONF-2027",
            name="Another Conf",
            venue="Room B",
            category="conference",
            event_datetime=future,
            ticket_price=Decimal("25.00"),
            seats_available=50,
        )
    )
    with pytest.raises(IntegrityError):
        db_session.commit()
    db_session.rollback()


def test_event_seats_available_cannot_be_negative(db_session: Session) -> None:
    future = datetime.now(UTC) + timedelta(days=2)
    db_session.add(
        Event(
            event_code="NEG-1",
            name="Bad Event",
            venue="Hall",
            category="concert",
            event_datetime=future,
            ticket_price=Decimal("10.00"),
            seats_available=-1,
        )
    )
    with pytest.raises(IntegrityError):
        db_session.commit()
    db_session.rollback()


def test_booking_records_user_event_total_price_and_status(
    db_session: Session,
) -> None:
    user = User(name="Jane", email="jane@example.com", password_hash="hash")
    event = Event(
        event_code="ROCK-01",
        name="Rock Night",
        venue="Arena",
        category="concert",
        event_datetime=datetime.now(UTC) + timedelta(days=10),
        ticket_price=Decimal("75.50"),
        seats_available=20,
    )
    db_session.add_all([user, event])
    db_session.commit()

    booking = Booking(
        user_id=user.id,
        event_id=event.id,
        tickets=3,
        total_price=Decimal("226.50"),
    )
    db_session.add(booking)
    db_session.commit()
    db_session.refresh(booking)

    assert booking.id is not None
    assert booking.status == BookingStatus.CONFIRMED
    assert booking.booked_at is not None
    assert booking.total_price == Decimal("226.50")
    assert booking.user.id == user.id
    assert booking.event.id == event.id


def test_booking_tickets_must_be_at_least_one(db_session: Session) -> None:
    user = User(name="Bob", email="bob@example.com", password_hash="hash")
    event = Event(
        event_code="SPORT-01",
        name="Derby",
        venue="Stadium",
        category="sports",
        event_datetime=datetime.now(UTC) + timedelta(days=3),
        ticket_price=Decimal("30.00"),
        seats_available=50,
    )
    db_session.add_all([user, event])
    db_session.commit()

    db_session.add(
        Booking(
            user_id=user.id,
            event_id=event.id,
            tickets=0,
            total_price=Decimal("0.00"),
        )
    )
    with pytest.raises(IntegrityError):
        db_session.commit()
    db_session.rollback()
