"""TDD tests for event management, RBAC, seat additions, and search endpoints."""

from datetime import UTC, datetime, timedelta

from fastapi.testclient import TestClient

from app.core.config import get_settings


def _get_admin_headers(client: TestClient) -> dict[str, str]:
    settings = get_settings()
    resp = client.post(
        "/api/auth/login",
        json={"email": settings.admin_email, "password": settings.admin_password},
    )
    assert resp.status_code == 200
    return {"Authorization": f"Bearer {resp.json()['access_token']}"}


def _get_user_headers(
    client: TestClient, email: str = "buyer@example.com"
) -> dict[str, str]:
    resp = client.post(
        "/api/auth/register",
        json={"name": "Buyer", "email": email, "password": "Password123!"},
    )
    assert resp.status_code == 201
    return {"Authorization": f"Bearer {resp.json()['access_token']}"}


def _event_payload(
    *,
    event_code: str = "EVT-100",
    name: str = "Indie Concert",
    venue: str = "City Arena",
    category: str = "concert",
    days_from_now: int = 10,
    ticket_price: float = 50.0,
    seats_available: int = 100,
) -> dict:
    return {
        "event_code": event_code,
        "name": name,
        "venue": venue,
        "category": category,
        "event_datetime": (datetime.now(UTC) + timedelta(days=days_from_now)).isoformat(),
        "ticket_price": ticket_price,
        "seats_available": seats_available,
    }


def test_events_endpoints_require_authentication(client: TestClient) -> None:
    assert client.get("/api/events").status_code == 401
    assert client.get("/api/events/search").status_code == 401
    assert client.post("/api/events", json=_event_payload()).status_code == 401
    assert client.put("/api/events/1", json={"name": "Updated"}).status_code == 401
    assert client.delete("/api/events/1").status_code == 401
    assert client.post("/api/events/1/add-seats", json={"seats": 10}).status_code == 401


def test_non_admin_cannot_create_update_delete_or_add_seats(
    client: TestClient,
) -> None:
    admin_headers = _get_admin_headers(client)
    user_headers = _get_user_headers(client)

    created = client.post("/api/events", json=_event_payload(), headers=admin_headers)
    assert created.status_code == 201
    event_id = created.json()["id"]

    assert (
        client.post(
            "/api/events",
            json=_event_payload(event_code="EVT-200"),
            headers=user_headers,
        ).status_code
        == 403
    )
    assert (
        client.put(
            f"/api/events/{event_id}",
            json={"name": "Hacked"},
            headers=user_headers,
        ).status_code
        == 403
    )
    assert client.delete(f"/api/events/{event_id}", headers=user_headers).status_code == 403
    assert (
        client.post(
            f"/api/events/{event_id}/add-seats",
            json={"seats": 10},
            headers=user_headers,
        ).status_code
        == 403
    )


def test_admin_create_rejects_duplicate_event_code(client: TestClient) -> None:
    admin_headers = _get_admin_headers(client)
    first = client.post(
        "/api/events",
        json=_event_payload(event_code="UNIQ-1"),
        headers=admin_headers,
    )
    assert first.status_code == 201

    dup = client.post(
        "/api/events",
        json=_event_payload(event_code="UNIQ-1", name="Different Name"),
        headers=admin_headers,
    )
    assert dup.status_code == 409
    assert "detail" in dup.json()


def test_list_events_returns_only_upcoming_events_sorted(client: TestClient) -> None:
    admin_headers = _get_admin_headers(client)
    user_headers = _get_user_headers(client)

    client.post(
        "/api/events",
        json=_event_payload(event_code="PAST-1", name="Past Show", days_from_now=-2),
        headers=admin_headers,
    )
    client.post(
        "/api/events",
        json=_event_payload(event_code="FUT-2", name="Later Show", days_from_now=15),
        headers=admin_headers,
    )
    client.post(
        "/api/events",
        json=_event_payload(event_code="FUT-1", name="Soon Show", days_from_now=3),
        headers=admin_headers,
    )

    resp = client.get("/api/events", headers=user_headers)
    assert resp.status_code == 200
    events = resp.json()
    assert [e["event_code"] for e in events] == ["FUT-1", "FUT-2"]


def test_admin_update_and_delete_event(client: TestClient) -> None:
    admin_headers = _get_admin_headers(client)
    user_headers = _get_user_headers(client)

    e1 = client.post(
        "/api/events",
        json=_event_payload(event_code="UPD-1", name="Original"),
        headers=admin_headers,
    ).json()
    client.post(
        "/api/events",
        json=_event_payload(event_code="UPD-2", name="Second"),
        headers=admin_headers,
    )

    # Updating to collide with another event's code fails with 409
    conflict = client.put(
        f"/api/events/{e1['id']}",
        json={"event_code": "UPD-2"},
        headers=admin_headers,
    )
    assert conflict.status_code == 409

    # Valid update succeeds
    updated = client.put(
        f"/api/events/{e1['id']}",
        json={"name": "Updated Concert", "ticket_price": 79.5},
        headers=admin_headers,
    )
    assert updated.status_code == 200
    assert updated.json()["name"] == "Updated Concert"
    assert updated.json()["ticket_price"] == 79.5

    # Delete removes event
    deleted = client.delete(f"/api/events/{e1['id']}", headers=admin_headers)
    assert deleted.status_code == 204

    listed = client.get("/api/events", headers=user_headers).json()
    assert [e["event_code"] for e in listed] == ["UPD-2"]


def test_admin_add_seats_increases_availability_and_validates_input(
    client: TestClient,
) -> None:
    admin_headers = _get_admin_headers(client)
    created = client.post(
        "/api/events",
        json=_event_payload(event_code="SEAT-1", seats_available=10),
        headers=admin_headers,
    ).json()

    resp = client.post(
        f"/api/events/{created['id']}/add-seats",
        json={"seats": 50},
        headers=admin_headers,
    )
    assert resp.status_code == 200
    assert resp.json()["seats_available"] == 60

    bad_zero = client.post(
        f"/api/events/{created['id']}/add-seats",
        json={"seats": 0},
        headers=admin_headers,
    )
    assert bad_zero.status_code in (400, 422)


def test_search_events_filters_by_name_venue_category_date_and_price(
    client: TestClient,
) -> None:
    admin_headers = _get_admin_headers(client)
    user_headers = _get_user_headers(client)

    client.post(
        "/api/events",
        json=_event_payload(
            event_code="SRCH-1",
            name="PyCon India",
            venue="Bengaluru Convention",
            category="conference",
            days_from_now=5,
            ticket_price=120.0,
        ),
        headers=admin_headers,
    )
    client.post(
        "/api/events",
        json=_event_payload(
            event_code="SRCH-2",
            name="Jazz Night",
            venue="Blue Note Club",
            category="concert",
            days_from_now=20,
            ticket_price=45.0,
        ),
        headers=admin_headers,
    )
    client.post(
        "/api/events",
        json=_event_payload(
            event_code="SRCH-3",
            name="Premier Derby",
            venue="Bengaluru Stadium",
            category="sports",
            days_from_now=35,
            ticket_price=80.0,
        ),
        headers=admin_headers,
    )

    by_name = client.get("/api/events/search?name=jazz", headers=user_headers).json()
    assert [e["event_code"] for e in by_name] == ["SRCH-2"]

    by_venue = client.get(
        "/api/events/search?venue=bengaluru", headers=user_headers
    ).json()
    assert [e["event_code"] for e in by_venue] == ["SRCH-1", "SRCH-3"]

    by_category = client.get(
        "/api/events/search?category=CONFERENCE", headers=user_headers
    ).json()
    assert [e["event_code"] for e in by_category] == ["SRCH-1"]

    by_price = client.get(
        "/api/events/search?min_price=50&max_price=100", headers=user_headers
    ).json()
    assert [e["event_code"] for e in by_price] == ["SRCH-3"]

    start_dt = (datetime.now(UTC) + timedelta(days=10)).isoformat()
    end_dt = (datetime.now(UTC) + timedelta(days=25)).isoformat()
    by_date = client.get(
        "/api/events/search",
        params={"start_date": start_dt, "end_date": end_dt},
        headers=user_headers,
    ).json()
    assert [e["event_code"] for e in by_date] == ["SRCH-2"]
