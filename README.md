# EventBook — Event Ticket Booking System

A full-stack **Event Ticket Booking System** built with **FastAPI**, **SQLAlchemy 2.0**, **PostgreSQL**, **React**, **TypeScript**, and **Tailwind CSS**, following a **Test-Driven Development (Red-Green-Refactor)** workflow.

---

## Project Overview

EventBook provides:

- **JWT Authentication & Role-Based Access Control (`user`, `admin`)**
  - Registration (`POST /api/auth/register`), login (`POST /api/auth/login`), and current profile (`GET /api/auth/me`).
  - Passwords hashed with Argon2 via `pwdlib[argon2]`.
  - Automatic idempotent admin account seeding on application startup.
- **Event Management & Search (Protected API)**
  - Upcoming events listing (`GET /api/events`) and multi-criteria search (`GET /api/events/search`) by name, venue, category, date range, and price range.
  - Admin-only creation (`POST /api/events`), updates (`PUT /api/events/:id`), deletion (`DELETE /api/events/:id`), and seat inventory additions (`POST /api/events/:id/add-seats`), with unique `event_code` enforcement.
- **Ticket Booking & Cancellation (Protected API)**
  - Concurrency-safe ticket booking (`POST /api/events/:id/book`) using PostgreSQL row-level locking (`SELECT ... FOR UPDATE`), validating whole-number ticket counts, seat availability, and rejecting past events.
  - Historical price snapshotting (`total_price = ticket_price * tickets` at booking time).
  - User booking history (`GET /api/bookings/me`) and owner-only cancellation (`POST /api/bookings/:id/cancel`) before the event starts, atomically restoring seats and preventing double cancellation.
- **Modern React + Tailwind SPA (`src/ui/`)**
  - Login & Registration views, Upcoming Events dashboard with live search/filters, Booking modal with disabled states for sold-out or started events, My Bookings view with conditional Cancel actions, and an Admin Console for event & seat management.

---

## Tech Stack

- **Backend:** Python 3.13+, FastAPI, SQLAlchemy 2.0, Alembic, PostgreSQL (`psycopg`), PyJWT, `pwdlib[argon2]`, `uv`
- **Backend Testing:** `pytest`, `httpx` (`TestClient`), `pytest-cov`
- **Frontend:** React 19, TypeScript, Vite, Tailwind CSS, `lucide-react`
- **Frontend Testing:** Vitest, React Testing Library, `jsdom`

---

## Local Setup & Running Locally

### Prerequisites

- Python `>= 3.13` and [`uv`](https://docs.astral.sh/uv/)
- Node.js (`>= 20`) and `npm`
- PostgreSQL database (local PostgreSQL, Docker Compose, or NeonDB)

### 1. Configure Environment Variables

Copy `.env.example` to `.env` and update your PostgreSQL connection strings and JWT secret:

```bash
cp .env.example .env
```

Key variables in `.env`:

- `DATABASE_URL` — Main PostgreSQL URL (`postgresql+psycopg://user:pass@host:5432/db`)
- `TEST_DATABASE_URL` — Separate PostgreSQL URL for `pytest`
- `JWT_SECRET_KEY` — Secret key (32+ characters recommended)
- `CORS_ORIGINS` — Allowed frontend origins (defaults to `http://localhost:5173,http://127.0.0.1:5173`)
- `ADMIN_NAME`, `ADMIN_EMAIL`, `ADMIN_PASSWORD` — Initial admin seeded on startup

### 2. Backend Setup & Migrations

```bash
# Install Python dependencies
uv sync

# Apply Alembic database migrations
uv run alembic upgrade head

# Start the FastAPI backend server
uv run uvicorn app.main:app --app-dir src --reload --host 127.0.0.1 --port 8000
```

The API will be available at `http://127.0.0.1:8000` (interactive docs at `http://127.0.0.1:8000/docs`).

### 3. Frontend Setup (`src/ui/`)

```bash
cd src/ui
npm install
npm run dev
```

The React app runs at `http://localhost:5173` and proxies `/api` requests to `http://127.0.0.1:8000`.

To create a production build:

```bash
cd src/ui
npm run build
```

---

## Running Tests

### Backend Tests (`pytest` + Coverage)

```bash
uv run pytest --cov=app --cov-report=term-missing -v
```

### Frontend Tests (`vitest`)

```bash
cd src/ui
npm test
```

See [TEST_REPORT.md](TEST_REPORT.md) for the full test run output and coverage summary (29/29 backend tests passing with 94% coverage; 3/3 frontend tests passing).

---

## Screenshots

> Add screenshots of the running application here (Upcoming Events dashboard, Ticket Booking modal, My Bookings page, and Admin Console) before final submission.

---

## My AI Usage

### AI Tools Used
- **Antigravity (Gemini)** — AI coding assistant integrated into the local IDE workspace.

### How AI Was Used
- **Environment & Configuration Debugging:** Diagnosed a malformed double-scheme PostgreSQL connection string in `.env` / `.env.example` and sanitized exposed credentials from `.env.example`.
- **TDD Workflow & Backend Architecture:** Collaborated in strict Red-Green-Refactor iterations to design and implement SQLAlchemy ORM models (`User`, `Event`, `Booking`), Alembic migrations, JWT authentication/RBAC, search filters, and row-locked ticket booking/cancellation services alongside comprehensive `pytest` suites.
- **Validation Edge Case Discovery:** Running TDD tests revealed that Pydantic's `EmailStr` rejected `.local` admin emails configured in `.env` (`admin@eventbook.local`), leading to a custom `ValidEmail` validator supporting `.local` domains while preserving format validation.
- **Frontend Implementation & Testing:** Built the React + TypeScript + Tailwind CSS components (`src/ui/`), API client, and Vitest + React Testing Library test suite, including resolving Node 26 `localStorage` test environment behavior and Vite client type declarations.

### Reflection on Impact
Using AI in a disciplined Red-Green-Refactor loop accelerated boilerplate creation and allowed more focus on domain invariants (concurrency locking, price snapshotting, past-event guards, and authorization boundaries). Writing tests before implementation caught subtle assumptions early (such as `.local` email validation and startup DB override handling), keeping both code quality and test coverage high.
