"""TDD tests for ticket booking, price snapshotting, and cancellation rules."""

from datetime import UTC, datetime, timedelta

from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.models import Event


def _login_admin(client: TestClient) -> dict[str, str]:
    settings = get_settings()
    resp = client.post(
        "/api/auth/login",
        json={"email": settings.admin_email, "password": settings.admin_password},
    )
    assert resp.status_code == 200
    return {"Authorization": f"Bearer {resp.json()['access_token']}"}


def _register_user(client: TestClient, email: str, name: str = "User") -> dict[str, str]:
    resp = client.post(
        "/api/auth/register",
        json={"name": name, "email": email, "password": "Password123!"},
    )
    assert resp.status_code == 201
    return {"Authorization": f"Bearer {resp.json()['access_token']}"}


def _create_event(
    client: TestClient,
    admin_headers: dict[str, str],
    *,
    code: str = "BOOK-1",
    days_from_now: int = 7,
    price: float = 40.0,
    seats: int = 10,
) -> dict:
    resp = client.post(
        "/api/events",
        json={
            "event_code": code,
            "name": "Symphony Live",
            "venue": "Grand Theatre",
            "category": "theatre",
            "event_datetime": (datetime.now(UTC) + timedelta(days=days_from_now)).isoformat(),
            "ticket_price": price,
            "seats_available": seats,
        },
        headers=admin_headers,
    )
    assert resp.status_code == 201
    return resp.json()


def test_booking_endpoints_require_authentication(client: TestClient) -> None:
    assert client.post("/api/events/1/book", json={"tickets": 1}).status_code == 401
    assert client.get("/api/bookings/me").status_code == 401
    assert client.post("/api/bookings/1/cancel").status_code == 401


def test_successful_booking_reduces_seats_and_snapshots_price(
    client: TestClient,
) -> None:
    admin_headers = _login_admin(client)
    user_headers = _register_user(client, "alice@example.com", "Alice")
    event = _create_event(client, admin_headers, price=55.5, seats=12)

    book_resp = client.post(
        f"/api/events/{event['id']}/book",
        json={"tickets": 3},
        headers=user_headers,
    )
    assert book_resp.status_code == 201
    booking = book_resp.json()
    assert booking["tickets"] == 3
    assert booking["total_price"] == 166.5
    assert booking["status"] == "confirmed"
    assert booking["event"]["id"] == event["id"]

    # Seats decreased by 3
    events = client.get("/api/events", headers=user_headers).json()
    assert events[0]["seats_available"] == 9

    # Price change after booking does not alter historical booking total_price
    client.put(
        f"/api/events/{event['id']}",
        json={"ticket_price": 99.0},
        headers=admin_headers,
    )
    my_bookings = client.get("/api/bookings/me", headers=user_headers).json()
    assert len(my_bookings) == 1
    assert my_bookings[0]["total_price"] == 166.5


def test_booking_rejects_invalid_ticket_counts_without_changing_seats(
    client: TestClient,
) -> None:
    admin_headers = _login_admin(client)
    user_headers = _register_user(client, "bob@example.com", "Bob")
    event = _create_event(client, admin_headers, seats=5)

    for bad_payload in ({"tickets": 0}, {"tickets": -2}, {"tickets": 1.5}, {"tickets": 6}):
        resp = client.post(
            f"/api/events/{event['id']}/book",
            json=bad_payload,
            headers=user_headers,
        )
        assert resp.status_code in (400, 422)

    events = client.get("/api/events", headers=user_headers).json()
    assert events[0]["seats_available"] == 5


def test_cannot_book_past_event(client: TestClient) -> None:
    admin_headers = _login_admin(client)
    user_headers = _register_user(client, "past@example.com")
    past_event = _create_event(
        client, admin_headers, code="PAST-EVT", days_from_now=-1, seats=20
    )

    resp = client.post(
        f"/api/events/{past_event['id']}/book",
        json={"tickets": 2},
        headers=user_headers,
    )
    assert resp.status_code == 400
    assert "past" in resp.json()["detail"].lower()


def test_my_bookings_returns_only_logged_in_users_bookings(client: TestClient) -> None:
    admin_headers = _login_admin(client)
    alice_headers = _register_user(client, "alice@example.com", "Alice")
    bob_headers = _register_user(client, "bob@example.com", "Bob")
    event = _create_event(client, admin_headers, seats=20)

    client.post(f"/api/events/{event['id']}/book", json={"tickets": 2}, headers=alice_headers)
    client.post(f"/api/events/{event['id']}/book", json={"tickets": 4}, headers=bob_headers)

    alice_bookings = client.get("/api/bookings/me", headers=alice_headers).json()
    assert len(alice_bookings) == 1
    assert alice_bookings[0]["tickets"] == 2


def test_cancel_booking_restores_seats_and_rejects_double_cancel(
    client: TestClient,
) -> None:
    admin_headers = _login_admin(client)
    alice_headers = _register_user(client, "alice@example.com", "Alice")
    bob_headers = _register_user(client, "bob@example.com", "Bob")
    event = _create_event(client, admin_headers, seats=10)

    booking = client.post(
        f"/api/events/{event['id']}/book",
        json={"tickets": 4},
        headers=alice_headers,
    ).json()

    # Another user cannot cancel Alice's booking
    forbidden = client.post(
        f"/api/bookings/{booking['id']}/cancel",
        headers=bob_headers,
    )
    assert forbidden.status_code == 403

    # Alice cancels her booking -> seats restored
    cancelled = client.post(
        f"/api/bookings/{booking['id']}/cancel",
        headers=alice_headers,
    )
    assert cancelled.status_code == 200
    assert cancelled.json()["status"] == "cancelled"

    events = client.get("/api/events", headers=alice_headers).json()
    assert events[0]["seats_available"] == 10

    # Cannot cancel twice
    double_cancel = client.post(
        f"/api/bookings/{booking['id']}/cancel",
        headers=alice_headers,
    )
    assert double_cancel.status_code == 409
    events_after = client.get("/api/events", headers=alice_headers).json()
    assert events_after[0]["seats_available"] == 10


def test_cannot_cancel_booking_after_event_has_started(
    client: TestClient, db_session: Session
) -> None:
    admin_headers = _login_admin(client)
    alice_headers = _register_user(client, "alice@example.com", "Alice")
    event = _create_event(client, admin_headers, code="START-1", days_from_now=2, seats=10)

    booking = client.post(
        f"/api/events/{event['id']}/book",
        json={"tickets": 2},
        headers=alice_headers,
    ).json()

    # Simulate the event having already started
    db_event = db_session.get(Event, event["id"])
    assert db_event is not None
    db_event.event_datetime = datetime.now(UTC) - timedelta(minutes=10)
    db_session.commit()

    resp = client.post(
        f"/api/bookings/{booking['id']}/cancel",
        headers=alice_headers,
    )
    assert resp.status_code == 400
    assert "started" in resp.json()["detail"].lower() or "past" in resp.json()["detail"].lower()
