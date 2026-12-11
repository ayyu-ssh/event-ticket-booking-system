"""Ticket booking and cancellation API endpoints."""

from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.api.dependencies import get_current_user
from app.db.session import get_db
from app.models.user import User
from app.schemas.booking import BookTicketsRequest, BookingResponse
from app.services.booking_service import (
    book_tickets,
    cancel_booking,
    list_user_bookings,
)

router = APIRouter(tags=["Bookings"])


@router.post(
    "/api/events/{event_id}/book",
    response_model=BookingResponse,
    status_code=status.HTTP_201_CREATED,
)
def book_event_tickets(
    event_id: int,
    payload: BookTicketsRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> BookingResponse:
    """Book tickets for an upcoming event."""
    booking = book_tickets(
        db,
        user_id=current_user.id,
        event_id=event_id,
        tickets=payload.tickets,
    )
    return BookingResponse.model_validate(booking)


@router.get("/api/bookings/me", response_model=list[BookingResponse])
def get_my_bookings(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> list[BookingResponse]:
    """View all bookings belonging to the logged-in user."""
    bookings = list_user_bookings(db, current_user.id)
    return [BookingResponse.model_validate(booking) for booking in bookings]


@router.post("/api/bookings/{booking_id}/cancel", response_model=BookingResponse)
def cancel_user_booking(
    booking_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> BookingResponse:
    """Cancel an upcoming booking owned by the logged-in user."""
    booking = cancel_booking(
        db,
        user_id=current_user.id,
        booking_id=booking_id,
    )
    return BookingResponse.model_validate(booking)
