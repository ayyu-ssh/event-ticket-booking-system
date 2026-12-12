# Test Report

Verified on **13 Dec 2026** against a real PostgreSQL database (no in-memory database is used anywhere in the suite).

| Item | Value |
| --- | --- |
| Backend runtime | Python 3.13.14, FastAPI, SQLAlchemy 2.0, `pytest` + `pytest-cov` |
| Database | PostgreSQL 16.16 (separate `event_booking_test` database) |
| Frontend runtime | Node 22, Vitest 2.1.9, React Testing Library, Vite 6.4.6 |

## Summary

| Suite | Passed | Failed | Notes |
| --- | --- | --- | --- |
| Backend (`pytest`) | **29** | 0 | **94 %** statement coverage of `src/app` |
| Frontend (`vitest`) | **3** | 0 | Login, booking, My Bookings, search and admin flows |
| Frontend production build (`tsc -b && vite build`) | Success | — | 1,587 modules transformed |

---

## Backend (`pytest` + `pytest-cov`)

```bash
uv run alembic upgrade head
uv run pytest --cov=app --cov-report=term-missing -v
```

Result: **29 passed in ~9 s.**

### Test inventory

| Module | Test | What it verifies |
| --- | --- | --- |
| `test_health.py` | `test_health_check_returns_ok` | `GET /api/health` returns `ok` |
| `test_models.py` | `test_create_user_defaults_to_standard_role` | New users default to the `user` role |
| | `test_user_email_must_be_unique` | Unique constraint on user email |
| | `test_event_code_must_be_unique` | Unique constraint on event code |
| | `test_event_seats_available_cannot_be_negative` | DB check constraint on seats |
| | `test_booking_records_user_event_total_price_and_status` | Booking stores user, event, tickets, total price, timestamp, status |
| | `test_booking_tickets_must_be_at_least_one` | DB check constraint on ticket count |
| `test_auth.py` | `test_register_creates_user_and_returns_token` | Registration returns a JWT and creates a `user` |
| | `test_register_duplicate_email_returns_conflict` | Duplicate email → `409` |
| | `test_register_rejects_short_password` | Short password rejected (`422`) |
| | `test_login_succeeds_with_valid_credentials` | Login returns a JWT |
| | `test_login_fails_with_wrong_password` | Wrong password → `401` |
| | `test_login_fails_for_unknown_user` | Unknown user → `401` |
| | `test_me_requires_valid_bearer_token` | `/api/auth/me` needs a valid token |
| | `test_ensure_admin_user_is_idempotent` | Admin seeding can run repeatedly without duplicates |
| `test_events.py` | `test_events_endpoints_require_authentication` | Event routes reject anonymous callers |
| | `test_non_admin_cannot_create_update_delete_or_add_seats` | RBAC: admin-only operations → `403` for users |
| | `test_admin_create_rejects_duplicate_event_code` | Duplicate event code rejected with a clear error |
| | `test_list_events_returns_only_upcoming_events_sorted` | Listing hides past events and sorts by date |
| | `test_admin_update_and_delete_event` | Update and delete by admin |
| | `test_admin_add_seats_increases_availability_and_validates_input` | Add-seats increments inventory; invalid input rejected |
| | `test_search_events_filters_by_name_venue_category_date_and_price` | Multi-criteria search |
| `test_bookings.py` | `test_booking_endpoints_require_authentication` | Booking routes reject anonymous callers |
| | `test_successful_booking_reduces_seats_and_snapshots_price` | Seats decrease; total = price × tickets |
| | `test_booking_rejects_invalid_ticket_counts_without_changing_seats` | Invalid counts rejected; seats unchanged |
| | `test_cannot_book_past_event` | Past events cannot be booked |
| | `test_my_bookings_returns_only_logged_in_users_bookings` | Users see only their own bookings |
| | `test_cancel_booking_restores_seats_and_rejects_double_cancel` | Owner-only cancel, seats restored, second cancel rejected |
| | `test_cannot_cancel_booking_after_event_has_started` | Cancellation blocked once the event has started |

### Coverage

```text
Name                                  Stmts   Miss  Cover   Missing
-------------------------------------------------------------------
src/app/api/dependencies.py              25      3    88%   28-29, 33
src/app/api/routes/auth.py               18      0   100%
src/app/api/routes/bookings.py           20      0   100%
src/app/api/routes/events.py             31      0   100%
src/app/core/config.py                   20      0   100%
src/app/core/exceptions.py               15      0   100%
src/app/core/security.py                 24      1    96%   55
src/app/db/base.py                        2      0   100%
src/app/db/session.py                    19      9    53%   16-17, 22-23, 28-33
src/app/main.py                          45      5    89%   31-36
src/app/models/booking.py                22      0   100%
src/app/models/event.py                  20      0   100%
src/app/models/user.py                   18      0   100%
src/app/schemas/auth.py                  30      1    97%   17
src/app/schemas/booking.py               25      0   100%
src/app/schemas/event.py                 70      5    93%   17, 24, 70, 76, 81
src/app/services/auth_service.py         40      1    98%   22
src/app/services/booking_service.py      50      4    92%   32, 38, 79, 91
src/app/services/event_service.py        78      3    96%   22, 106, 127
-------------------------------------------------------------------
TOTAL                                   576     32    94%
```

Uncovered lines are mostly defensive branches and process-level wiring that the test client bypasses: the production session factory in `db/session.py` (tests inject their own session), the non-override startup path in `main.py`, and a few schema/service guard clauses.

---

## Frontend (`vitest` + `tsc` + `vite build`)

```bash
cd src/ui
npm test
npm run build
```

**Vitest — `src/App.test.tsx`: 3 passed, 0 failed**

| Test | What it verifies |
| --- | --- |
| `allows login, displays upcoming events, disables sold-out booking, and books tickets` | Sign-in, event dashboard, disabled "Sold Out" button, booking confirmation flow |
| `shows My Bookings with Cancel button only for cancellable bookings` | My Bookings list; Cancel shown only for confirmed bookings |
| `supports event search filters and admin console actions` | Search filters and the admin add-seats action |

**Production build:** `tsc -b && vite build` completed without type errors.

```text
dist/index.html                   0.47 kB │ gzip:  0.32 kB
dist/assets/index-*.css          18.85 kB │ gzip:  4.18 kB
dist/assets/index-*.js          265.56 kB │ gzip: 78.91 kB
```

Frontend code coverage is not measured; the Vitest suite covers the main user journeys end to end against a mocked API client.

---

## Notes

- Test output includes one third-party deprecation warning from Starlette's `TestClient` about `httpx`; it does not affect results.
- The backend suite needs `TEST_DATABASE_URL` to point at an existing PostgreSQL database (see the README for setup).
