# EventBook — Event Ticket Booking System

A full-stack event ticketing application built as a **TDD kata**. Users register, browse and search upcoming events, book tickets and cancel bookings; admins manage events and seat inventory.

- **Live demo:** <https://event-ticket-booking-system-rtem.onrender.com/>
- **Backend:** FastAPI · SQLAlchemy 2.0 · Alembic · PostgreSQL · JWT auth
- **Frontend:** React 19 · TypeScript · Vite · Tailwind CSS
- **Process:** Red → Green test-first commits for the backend, with AI assistance disclosed in commit trailers and in [My AI Usage](#my-ai-usage)

---

## Table of Contents

1. [Live Demo](#live-demo)
2. [Features](#features)
3. [Screenshots](#screenshots)
4. [Tech Stack](#tech-stack)
5. [Project Structure](#project-structure)
6. [API Reference](#api-reference)
7. [Business Rules and How They Are Enforced](#business-rules-and-how-they-are-enforced)
8. [Getting Started (Local)](#getting-started-local)
9. [Running with Docker](#running-with-docker)
10. [Running the Tests](#running-the-tests)
11. [Development Process (TDD)](#development-process-tdd)
12. [Design Decisions](#design-decisions)
13. [My AI Usage](#my-ai-usage)

---

## Live Demo

**<https://event-ticket-booking-system-rtem.onrender.com/>**

The application is deployed on Render. Create an account from the **Create Account** tab to browse events, book tickets and manage your bookings. If the service has been idle, the first request may take a little while to respond while the host wakes up.

---

## Features

**Authentication & roles**
- Register and log in; the API issues a JWT (HS256) that protects every event and booking endpoint.
- Two roles, `user` and `admin`. Passwords are hashed with Argon2 (`pwdlib[argon2]`).
- An admin account is seeded idempotently on application startup from environment variables.

**Events**
- Dashboard of upcoming events, sorted by date.
- Multi-criteria search: name, venue, category, date range and price range.
- Admin-only create, update, delete and add-seats. Event codes are unique.

**Bookings**
- Choose how many tickets to book; the total is shown before confirming.
- The Book button is disabled when an event is sold out or has already started.
- "My Bookings" lists the user's bookings with a Cancel button on those that can still be cancelled.
- Booking and cancellation run under PostgreSQL row locks, so concurrent requests cannot oversell seats.

---

## Screenshots

| Sign in / Create account | Upcoming events with search & filters |
| --- | --- |
| ![Login](assets/screenshots/01-login.png) | ![Upcoming events](assets/screenshots/02-upcoming-events-search.png) |

| Book tickets (live total) | Ticket-count validation |
| --- | --- |
| ![Booking modal](assets/screenshots/03-book-tickets-modal.png) | ![Ticket validation](assets/screenshots/04-ticket-count-validation.png) |

| My Bookings (confirmed & cancelled) | Admin Console |
| --- | --- |
| ![My Bookings](assets/screenshots/05-my-bookings.png) | ![Admin Console](assets/screenshots/06-admin-console.png) |

**Duplicate event code rejected with a clear error (admin):**

![Duplicate event code](assets/screenshots/07-duplicate-event-code-error.png)

---

## Tech Stack

| Layer | Technology |
| --- | --- |
| API | Python 3.13, FastAPI, Pydantic v2, `pydantic-settings` |
| Persistence | PostgreSQL, SQLAlchemy 2.0 (`psycopg` 3), Alembic migrations |
| Security | PyJWT, `pwdlib[argon2]` |
| Backend tests | `pytest`, FastAPI `TestClient` (`httpx`), `pytest-cov` against a real PostgreSQL test database |
| Frontend | React 19, TypeScript, Vite, Tailwind CSS 3, `lucide-react` |
| Frontend tests | Vitest, React Testing Library, jsdom |
| Tooling | `uv` (Python), npm, Docker + Nginx |

---

## Project Structure

```text
.
├── alembic/                    # Migration environment and versions
├── assets/screenshots/           # Screenshots used in this README
├── scripts/init-test-db.sql    # Creates the test database
├── src/
│   ├── app/                    # FastAPI application
│   │   ├── api/                # Routers (auth, events, bookings) and dependencies (JWT, RBAC)
│   │   ├── core/               # Settings, security helpers, domain exceptions
│   │   ├── db/                 # Engine / session factory
│   │   ├── models/             # SQLAlchemy models: User, Event, Booking
│   │   ├── schemas/            # Pydantic request/response schemas
│   │   ├── services/           # Business logic (auth, events, bookings)
│   │   └── main.py             # App factory, CORS, error handler, admin seeding
│   ├── ui/                     # React + Tailwind SPA (Vite)
│   │   └── src/                # components/, api/client.ts, App.tsx, App.test.tsx
│   └── Dockerfile              # Backend image
├── tests/                      # Backend test suite (pytest)
├── docker-compose.yml
├── TEST_REPORT.md
└── pyproject.toml
```

The backend is layered so that HTTP concerns stay in `api/`, business rules in `services/`, and persistence in `models/`. Services raise transport-independent domain errors (`NotFoundError`, `ConflictError`, `ValidationError`, `AuthorizationError`, `AuthenticationError`), which one exception handler in `main.py` maps to HTTP status codes.

---

## API Reference

Interactive docs are served at `http://127.0.0.1:8000/docs` when the backend is running. All endpoints except register, login and health require `Authorization: Bearer <token>`.

| Method | Path | Access | Description |
| --- | --- | --- | --- |
| `POST` | `/api/auth/register` | Public | Create a user account; returns a JWT |
| `POST` | `/api/auth/login` | Public | Authenticate; returns a JWT |
| `GET` | `/api/auth/me` | User | Current user's profile |
| `GET` | `/api/events` | User | Upcoming events (`?include_past=true` for all) |
| `GET` | `/api/events/search` | User | Filter by `name`, `venue`, `category`, `start_date`, `end_date`, `min_price`, `max_price` |
| `POST` | `/api/events` | Admin | Create an event |
| `PUT` | `/api/events/{id}` | Admin | Update an event |
| `DELETE` | `/api/events/{id}` | Admin | Delete an event |
| `POST` | `/api/events/{id}/add-seats` | Admin | Body `{ "seats": 50 }` |
| `POST` | `/api/events/{id}/book` | User | Body `{ "tickets": 2 }` |
| `GET` | `/api/bookings/me` | User | The caller's bookings, newest first |
| `POST` | `/api/bookings/{id}/cancel` | Owner | Cancel a booking |
| `GET` | `/api/health` | Public | Liveness check |

Errors use a consistent shape, `{ "detail": "<message>" }`, with these status codes: `400` business-rule violation, `401` missing/invalid token, `403` insufficient permission or not the booking owner, `404` not found, `409` conflict (duplicate email, duplicate event code, already cancelled), `422` malformed request body.

**Example**

```bash
# Log in
curl -s -X POST http://127.0.0.1:8000/api/auth/login \
  -H "Content-Type: application/json" \
  -d '{"email":"admin@eventbook.local","password":"AdminPass123!"}'

# Book two tickets (replace $TOKEN and the event id)
curl -s -X POST http://127.0.0.1:8000/api/events/1/book \
  -H "Authorization: Bearer $TOKEN" -H "Content-Type: application/json" \
  -d '{"tickets": 2}'
```

---

## Business Rules and How They Are Enforced

| Rule from the brief | Enforcement | Test |
| --- | --- | --- |
| Event code is unique; duplicates rejected with a clear error | Unique DB constraint + service check on create **and** update → `409 Event code 'X' already exists.` | `test_event_code_must_be_unique`, `test_admin_create_rejects_duplicate_event_code` |
| Tickets are a whole number ≥ 1 and ≤ seats available; seats unchanged on failure | `StrictInt` + `ge=1` in the schema, availability check in the service, DB check constraint `tickets >= 1` | `test_booking_rejects_invalid_ticket_counts_without_changing_seats`, `test_booking_tickets_must_be_at_least_one` |
| Past events cannot be booked | Service compares the event time with the current UTC time | `test_cannot_book_past_event` |
| Booking stores user, event, tickets, total price (price at booking time × tickets), timestamp and status | `Booking` row with price snapshotted as `Decimal` at booking time | `test_successful_booking_reduces_seats_and_snapshots_price`, `test_booking_records_user_event_total_price_and_status` |
| Only the booking's owner can cancel, and only before the event starts | Ownership check → `403`; start-time check → `400` | `test_cancel_booking_restores_seats_and_rejects_double_cancel`, `test_cannot_cancel_booking_after_event_has_started` |
| Cancelling returns seats and cannot be repeated | Status flipped to `cancelled`, seats restored in the same transaction; second cancel → `409` | `test_cancel_booking_restores_seats_and_rejects_double_cancel` |
| Admin-only operations | `require_admin` dependency on create, update, delete, add-seats | `test_non_admin_cannot_create_update_delete_or_add_seats` |
| Users only see their own bookings | Query filtered by the authenticated user's id | `test_my_bookings_returns_only_logged_in_users_bookings` |

---

## Getting Started (Local)

### Prerequisites

- Python **3.13+** and [`uv`](https://docs.astral.sh/uv/)
- Node.js **20+** and npm
- A running PostgreSQL instance (local install, Docker, or a hosted database such as Neon)

### 1. Configure the environment

```bash
cp .env.example .env
```

| Variable | Purpose |
| --- | --- |
| `DATABASE_URL` | Application database, e.g. `postgresql+psycopg://postgres:postgres@localhost:5432/event_booking` |
| `TEST_DATABASE_URL` | Separate database used only by `pytest` |
| `JWT_SECRET_KEY` | Signing key — use a random value of 32+ characters outside development |
| `JWT_ALGORITHM`, `ACCESS_TOKEN_EXPIRE_MINUTES` | Token settings (`HS256`, `60`) |
| `CORS_ORIGINS` | Comma-separated allowed frontend origins |
| `ADMIN_NAME`, `ADMIN_EMAIL`, `ADMIN_PASSWORD` | Admin account seeded on startup |

Create the two databases if they do not exist yet:

```bash
psql -U postgres -c "CREATE DATABASE event_booking;"
psql -U postgres -c "CREATE DATABASE event_booking_test;"
```

### 2. Run the backend

```bash
uv sync                         # install dependencies
uv run alembic upgrade head     # create tables
uv run uvicorn app.main:app --app-dir src --reload --host 127.0.0.1 --port 8000
```

API: <http://127.0.0.1:8000> · Swagger UI: <http://127.0.0.1:8000/docs>

### 3. Run the frontend

```bash
cd src/ui
npm install
npm run dev
```

App: <http://localhost:5173> (Vite proxies `/api` to the backend on port 8000).

### 4. Sign in

Admin credentials come from `.env` (defaults from `.env.example`): **`admin@eventbook.local`** / **`AdminPass123!`**. Create a normal user from the **Create Account** tab. Change the admin password and `JWT_SECRET_KEY` for any non-local deployment.

---

## Running with Docker

The repository includes a backend image (`src/Dockerfile`, built with `uv`) and a frontend image (`src/ui/Dockerfile`, multi-stage build served by Nginx). Both containers listen on port **10000**; `docker-compose.yml` publishes them on **8000** (API) and **5173** (UI).

```bash
cp .env.example .env
# Point DATABASE_URL at a PostgreSQL instance reachable from inside the container
# (a hosted database, or host.docker.internal instead of localhost on Docker Desktop).

docker compose up --build
docker compose run --rm backend uv run --no-sync alembic upgrade head   # first run only
```

- UI: <http://localhost:5173>
- API: <http://localhost:8000> (docs at `/docs`)

The frontend build reads `VITE_API_BASE_URL` (set in `docker-compose.yml` to `http://localhost:8000`); make sure that origin is listed in `CORS_ORIGINS`.

---

## Running the Tests

### Backend

Requires PostgreSQL and a `TEST_DATABASE_URL` in `.env`. The suite runs against a real database, never an in-memory one.

```bash
uv run pytest --cov=app --cov-report=term-missing -v
```

### Frontend

```bash
cd src/ui
npm test            # Vitest + React Testing Library
npm run build       # type-check (tsc) and production build
```

### Latest results

| Suite | Result |
| --- | --- |
| Backend (`pytest`) | **29 passed, 0 failed** — **94 %** statement coverage |
| Frontend (`vitest`) | **3 passed, 0 failed** |
| Frontend production build (`tsc -b && vite build`) | Succeeds |

The full per-test breakdown and coverage table are in **[TEST_REPORT.md](TEST_REPORT.md)**.

---

## Development Process (TDD)

The backend was built in strict **test-first** increments. Each feature has a commit that adds failing tests (`test: … (red)`) immediately followed by the commit that makes them pass (`feat: … (green)`):

| Increment | Red commit | Green commit | Tests passing after |
| --- | --- | --- | --- |
| Project scaffold + health check | — | `9e7504c` | baseline |
| ORM models, constraints, migration | `fc6fa54` | `3bc7cbb` | 7 |
| Auth, JWT, RBAC, admin seeding | `6695759` | `40be763` | 15 |
| Events CRUD, search, add-seats | `445ddff` | `9700122` | 22 |
| Booking and cancellation | `2d71a37` | `26595aa` | 29 |

Afterwards the React/Tailwind SPA was added together with its Vitest suite (`57d3cb8`), followed by documentation, dependency clean-up and Docker packaging.

View the sequence with:

```bash
git log --oneline --reverse
```

---

## Design Decisions

- **Row-level locking for inventory.** `book_tickets` and `cancel_booking` use `SELECT … FOR UPDATE`, so concurrent requests serialize per event and seats can never go negative. A database check constraint (`seats_available >= 0`) is a second line of defence.
- **Price snapshot.** `total_price` is computed at booking time from the then-current ticket price using `Decimal`, so later price edits never alter past bookings.
- **Money as `Decimal` / `NUMERIC(10, 2)`.** No floating-point arithmetic on prices.
- **Strict input validation.** `StrictInt` rejects `"2"`, `2.5` and `true` as ticket counts; invalid input never touches the seat count.
- **Timezone-aware datetimes.** Event times are stored as `timestamptz` and compared in UTC; naive input is treated as UTC.
- **Domain errors decoupled from HTTP.** Services raise typed exceptions; a single handler maps them to responses, keeping business logic testable without a web layer.
- **Custom email validator.** Pydantic's `EmailStr` rejects reserved TLDs such as `.local`, which the seeded admin uses, so a `ValidEmail` type keeps format validation while accepting `.local`.
- **Cascade deletes.** Deleting an event also removes its bookings (`ON DELETE CASCADE`).
- **Separate test database.** Tests run against PostgreSQL (`TEST_DATABASE_URL`), so constraints, locking and enums behave exactly as in production.

---

## My AI Usage

### Which AI tools I used

- **Antigravity (Gemini)** — an AI coding assistant running inside my IDE workspace. It is the only AI tool used for the code in this repository, and it is credited as a co-author in the commit history.

### How I used it

| Area | What the AI helped with | Commits |
| --- | --- | --- |
| **Scaffolding & environment** | Generated the initial FastAPI project layout and baseline health test; diagnosed a malformed double-scheme PostgreSQL URL in `.env.example` and replaced example credentials with placeholders. | `9e7504c` |
| **Data model** | Drafted the `User`, `Event` and `Booking` SQLAlchemy models, check/unique constraints and the Alembic migration, together with the failing model tests written first. | `fc6fa54`, `3bc7cbb` |
| **Auth & security** | Wrote tests first for registration, login, duplicate emails, the JWT guard and idempotent admin seeding, then the password hashing, JWT utilities, RBAC dependencies and routes. | `6695759`, `40be763` |
| **Events** | Tests first for CRUD, admin-only guards, unique event code, listing and multi-criteria search, then schemas, service layer and routes. | `445ddff`, `9700122` |
| **Bookings** | Tests first for ticket-count validation, price snapshotting, past-event rejection, booking isolation between users, owner-only cancellation, seat restoration and double-cancel prevention, then the row-locked booking and cancellation service. | `2d71a37`, `26595aa` |
| **Frontend** | Built the React + TypeScript + Tailwind components, API client and Vitest suite; resolved a Node `localStorage` problem in the test environment and Vite client type declarations. | `57d3cb8` |

**Concrete examples where testing and debugging with the AI changed the outcome**

1. **`.local` emails rejected.** While the auth tests were running, Pydantic's `EmailStr` refused the seeded admin address `admin@eventbook.local`. This was resolved with a custom `ValidEmail` type that keeps format validation but permits `.local` domains (commit `9700122`).
2. **Startup seeding vs. the test database.** Writing the tests first surfaced how admin seeding at startup interacts with the test-database override; `main.py` now seeds through the overridden session when one is present.
3. **Malformed connection string.** A doubled scheme in the database URL in `.env.example` was diagnosed and fixed, and the example credentials were replaced with placeholders (commit `9e7504c`).
4. **Frontend test environment.** Getting Vitest running required working around `localStorage` behaviour in the Node test environment and adding the Vite client type declarations (commit `57d3cb8`).

### How I verified the AI's output

- **Tests first.** The red/green sequence meant AI-generated code had to satisfy tests that described the required behaviour before the implementation existed.
- **Real database.** Tests run against PostgreSQL, so constraints, enums and row locking are exercised for real rather than mocked.
- **Manual testing.** I used the running application end to end (see the screenshots above: duplicate event code, ticket-limit validation, booking, cancellation and the admin console).
- **Transparency.** AI-assisted commits carry a `Co-authored-by: Antigravity (Gemini)` trailer, and the exported AI conversation history is stored unedited in the [`prompts/`](prompts/) folder at the repository root.

### Reflection

Using an AI assistant inside a red-green loop sped up the repetitive parts of the project — boilerplate, schemas, fixtures and component scaffolding — and left more time for the parts that carry real risk: concurrency control on seat inventory, price snapshotting, authorization boundaries and the past-event guards. Writing tests first is what made that safe. The AI could propose an implementation quickly, and the tests said immediately whether it met the requirement, which caught subtle assumptions early (the `.local` email case and the startup database override are two examples).

The trade-off is that generated code and generated tests can both be confidently wrong in the same way, so a green test run is evidence, not proof. I therefore treated the assessment brief as the source of truth: the business-rule table above maps each rule to the code that enforces it and the test that covers it, and the application was also exercised manually in the browser.
