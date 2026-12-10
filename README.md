# PH EVENTZ

> Discover what's happening in Port Harcourt.

A hyper-local event discovery platform for Port Harcourt, Nigeria — concerts, parties, church services, comedy shows, venues, planners, and vendors in one mobile-first web app.

[![Python](https://img.shields.io/badge/python-3.11+-blue.svg)](https://www.python.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.115-009688.svg)](https://fastapi.tiangolo.com/)
[![PostgreSQL](https://img.shields.io/badge/PostgreSQL-15+-336791.svg)](https://www.postgresql.org/)
[![License](https://img.shields.io/badge/license-MIT-green.svg)](LICENSE)

---

## Table of contents

1. [Overview](#overview)
2. [Tech stack](#tech-stack)
3. [Features](#features)
4. [Architecture](#architecture)
5. [Project structure](#project-structure)
6. [Getting started](#getting-started)
7. [Environment variables](#environment-variables)
8. [Database migrations](#database-migrations)
9. [Running the app](#running-the-app)
10. [API reference](#api-reference)
11. [Data model](#data-model)
12. [Authentication](#authentication)
13. [Adding a new app](#adding-a-new-app)
14. [Deployment](#deployment)
15. [Troubleshooting](#troubleshooting)
16. [Roadmap](#roadmap)

---

## Overview

PH EVENTZ was originally a React + Vite + Supabase SPA. This repository is a **full rewrite** on:

- **FastAPI** for the HTTP layer (server-rendered + JSON API)
- **Jinja2** for server-side HTML rendering (SEO-friendly)
- **PostgreSQL** as the single backend (no Supabase)
- **Vanilla JS + CSS** on the client (no build step)

The layout follows **Django conventions** (apps per domain, `models.py`, `urls.py`, `urls.py`, `services.py`) so contributors familiar with Django feel at home — but runs on FastAPI.

### Target users

| Persona | Need |
|---------|------|
| **Chidi, 24** (party-goer) | Discover weekend parties, book tickets |
| **Ngozi, 32** (organiser) | List events, sell tickets, get paid |
| **Amaka, 28** (venue owner) | Get discovered, manage bookings |
| **Uche, 35** (vendor) | Reach organisers, receive enquiries |
| **Admin** (internal) | Moderate listings, manage commission |

---

## Tech stack

| Layer | Technology | Version |
|-------|-----------|---------|
| Language | Python | 3.11+ |
| HTTP framework | FastAPI | 0.115 |
| ASGI server | Uvicorn | 0.32 |
| Templating | Jinja2 | 3.1 |
| ORM | SQLAlchemy (async) | 2.0 |
| DB driver | asyncpg | 0.29 |
| Migrations | Alembic | 1.13 |
| Validation | Pydantic v2 | 2.5 |
| Auth | JWT (PyJWT) + bcrypt (passlib) | — |
| Database | PostgreSQL | 15+ |
| Frontend | Vanilla JS (ES2020) + CSS3 | — |
| Fonts | Google Fonts (Sora, Plus Jakarta Sans) | — |

---

## Features

### MVP-1 (this release)

- ✅ Homepage (hero, live ticker, categories, featured events)
- ✅ Events listing with category filter, free-only toggle, search
- ✅ Event detail page (banner, facts, map, share)
- ✅ Favourites (local + DB, live counts)
- ✅ Sign up / sign in / profile (JWT auth)
- ✅ Saved events page
- ✅ About / Contact pages
- ✅ Onboarding flow (first visit)
- ✅ Dark mode toggle
- ✅ EN ↔ Pidgin language toggle
- ✅ Server-rendered HTML for SEO

### MVP-2

- Event centers directory
- Event planners directory
- Vendor marketplace
- Center / vendor / planner registration
- Venue owner dashboard

### MVP-3

- Creator dashboard (create/edit events)
- Ticket types manager
- Payouts + payout queue
- Analytics dashboard
- QR scanner (staff check-in)
- Real payment integration (Paystack)

### MVP-4

- Admin dashboard
- Sponsorships + affiliate links
- Safety reports
- Notifications
- Wallet + transactions
- Artist profile, livestream

---

## Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                         BROWSER                             │
│                                                             │
│  ┌────────────────────────────────────────────────────────┐ │
│  │ Server-rendered HTML (Jinja2)                          │ │
│  │ + /static/css/style.css                                │ │
│  │ + /static/js/api.js   (fetch wrapper)                  │ │
│  │ + /static/js/app.js   (UI behaviour)                   │ │
│  └────────────────────────────────────────────────────────┘ │
│      │                  │                                   │
│      │ page nav         │ fetch /api/*                      │
└──────┼──────────────────┼───────────────────────────────────┘
       │                  │
       ▼                  ▼
┌─────────────────────────────────────────────────────────────┐
│                     FastAPI (main.py)                       │
│                                                             │
│  users/    events/    creator/    venues/                   │
│  vendors/  finance/   misc/                                 │
│                                                             │
│  Each app: models · schemas · services · views · urls       │
└──────────────────────────────┬──────────────────────────────┘
                               │ asyncpg
                               ▼
┌─────────────────────────────────────────────────────────────┐
│                     PostgreSQL 15+                          │
│                                                             │
│  23 tables · FKs · CHECK constraints · indexes              │
└─────────────────────────────────────────────────────────────┘
```

### Design principles

1. **Server-rendered first.** Public pages render on the server for SEO and instant paint.
2. **Progressive enhancement.** Interactivity (favourites, auth, filters) is added by `app.js` on top.
3. **One model, one migration.** Every table is owned by a specific app's `models.py`.
4. **Services are the business layer.** Views stay thin; `services.py` holds queries.
5. **Stateless.** FastAPI nodes can scale horizontally behind any load balancer.

---

## Project structure

```
ph-eventz/
├── core/                  Shared infrastructure (config, DB, auth)
│   ├── config.py          Settings from .env
│   ├── db.py              Async engine + session
│   ├── security.py        JWT + password hashing
│   └── deps.py            FastAPI dependencies (get_user, get_admin, ...)
│
├── users/                 App: users & profiles
│   ├── models.py          Profile
│   ├── schemas.py         RegisterIn, LoginIn, UserOut
│   ├── services.py        CRUD logic
│   ├── views.py           FastAPI route handlers
│   └── urls.py            APIRouter (`/api/auth`)
│
├── events/                App: events, tickets, favourites
│   ├── models.py          CreatorEvent, TicketType, Transaction, EventFavourite
│   ├── schemas.py         EventIn, EventOut, TicketTypeIn, ...
│   ├── services.py        list_published_events, create_event, ...
│   ├── views.py
│   └── urls.py            (`/api/events`)
│
├── creator/               App: creator tools (settings, payouts, streams)
│   ├── models.py          CreatorSettings, ArtistProfile, PayoutRequest,
│   │                      CreatorCheckIn, Livestream, SponsorshipRequest,
│   │                      AffiliateLink
│   ├── schemas.py
│   ├── services.py
│   ├── views.py
│   └── urls.py            (`/api/creator`)
│
├── venues/                App: event centers
│   ├── models.py          EventCenter
│   ├── schemas.py
│   ├── services.py
│   ├── views.py
│   └── urls.py            (`/api/centers`)
│
├── vendors/               App: vendor marketplace
│   ├── models.py          Vendor, VendorApplication, VendorEnquiry
│   ├── schemas.py
│   ├── services.py
│   ├── views.py
│   └── urls.py            (`/api/vendors`)
│
├── finance/               App: wallet, payment methods, tickets
│   ├── models.py          WalletAccount, WalletTransaction,
│   │                      PaymentMethod, EventTicket
│   ├── schemas.py
│   ├── services.py
│   ├── views.py
│   └── urls.py            (`/api/finance`)
│
├── misc/                  App: settings, notifications, safety, admin
│   ├── models.py          PlatformSettings, UserNotification, SafetyReport
│   ├── schemas.py
│   ├── services.py
│   ├── views.py
│   └── urls.py            (`/api/admin`, `/api/notifications`, ...)
│
├── migrations/            Alembic
│   ├── env.py
│   └── versions/0001_initial.py
│
├── web/                   All static assets + templates
│   ├── templates/
│   │   ├── base.html
│   │   ├── partials/      Reusable fragments
│   │   └── pages/         One per route
│   └── static/
│       ├── css/style.css
│       ├── js/api.js
│       ├── js/app.js
│       └── data/seed_events.json
│
├── main.py                FastAPI app + page routes
├── manage.py              CLI helper (`db init`, `db seed`, `run`)
├── seed.py                Script to seed seed_events into DB
├── requirements.txt
├── .env.example
└── alembic.ini
```

---

## Getting started

### Prerequisites

- Python 3.11+
- PostgreSQL 15+ (running locally or remote)
- `git`

### 1. Clone and install

```bash
git clone <your-repo> ph-eventz && cd ph-eventz
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

### 2. Create the database

```bash
createdb pheventz
# or with psql:
# psql -c 'CREATE DATABASE pheventz;'
```

### 3. Configure environment

```bash
cp .env.example .env
```

Edit `.env` — set `DATABASE_URL`, and generate a `SECRET_KEY`:

```bash
openssl rand -hex 32
```

### 4. Run migrations

```bash
alembic upgrade head
```

This creates all 23 tables. To seed the default platform settings row + sample events:

```bash
python seed.py
```

### 5. Start the dev server

```bash
uvicorn main:app --reload --port 8000
```

Open **http://localhost:8000**

---

## Environment variables

| Variable | Required | Default | Description |
|----------|:--------:|---------|-------------|
| `DATABASE_URL` | ✅ | — | Postgres URL with `+asyncpg` driver |
| `SECRET_KEY` | ✅ | `CHANGE_ME` | JWT signing key (32+ bytes) |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | — | `10080` | JWT lifetime (default 7 days) |
| `SQL_ECHO` | — | `false` | Log all SQL statements |
| `CORS_ORIGINS` | — | `["http://localhost:8000"]` | JSON array of allowed origins |
| `AUTO_CREATE_TABLES` | — | `true` | Auto-create tables on startup (dev only) |

Example `.env`:

```bash
DATABASE_URL=postgresql+asyncpg://postgres:postgres@localhost:5432/pheventz
SECRET_KEY=a1b2c3d4e5f6...
ACCESS_TOKEN_EXPIRE_MINUTES=10080
SQL_ECHO=false
CORS_ORIGINS=["http://localhost:8000"]
AUTO_CREATE_TABLES=true
```

---

## Database migrations

Migrations are managed by **Alembic** in `migrations/`.

### Run all pending migrations

```bash
alembic upgrade head
```

### Roll back one migration

```bash
alembic downgrade -1
```

### Create a new migration after changing a model

```bash
alembic revision --autogenerate -m "add user avatar"
alembic upgrade head
```

### Show current revision

```bash
alembic current
```

### Show migration history

```bash
alembic history --verbose
```

> **Fresh start?** Drop the DB and re-run `alembic upgrade head`.
>
> ```bash
> dropdb pheventz && createdb pheventz
> alembic upgrade head
> ```

### Initial migration

`migrations/versions/0001_initial.py` creates all 23 tables in FK-dependency order:

1. `profiles` (no FKs)
2. `creator_settings`, `artist_profiles` (FK → profiles)
3. `creator_events`, `event_centers`, `vendors` (FK → profiles)
4. `ticket_types` (FK → creator_events)
5. `transactions` (FK → profiles, creator_events, ticket_types)
6. `event_favourites`, `event_tickets`, `wallet_accounts`, `wallet_transactions`, `payment_methods`
7. `payout_requests`, `creator_checkins`, `livestreams`
8. `vendor_applications`, `vendor_enquiries`, `sponsorship_requests`, `affiliate_links`
9. `platform_settings`, `user_notifications`, `safety_reports`

---

## Running the app

### Development

```bash
uvicorn main:app --reload --port 8000
```

Auto-reloads on file changes. Logs are human-readable.

### Production

```bash
gunicorn main:app \
    -w 4 \
    -k uvicorn.workers.UvicornWorker \
    -b 0.0.0.0:8000 \
    --access-logfile - \
    --error-logfile -
```

Or via `manage.py`:

```bash
python manage.py run --port 8000
```

### Tests

```bash
pytest -v
```

(Fixtures and tests TBD — see Roadmap.)

---

## API reference

All JSON endpoints are prefixed with `/api/`. Authentication uses `Authorization: Bearer <jwt>`.

### Auth (`users/`)

| Method | Path | Auth | Purpose |
|--------|------|------|---------|
| POST | `/api/auth/register` | — | Create account, returns token |
| POST | `/api/auth/login` | — | Sign in, returns token |
| GET | `/api/auth/me` | user | Current profile |

### Events (`events/`)

| Method | Path | Auth | Purpose |
|--------|------|------|---------|
| GET | `/api/events` | — | List published events (`?category=&q=&free_only=`) |
| GET | `/api/events/{id}` | — | Event detail |
| GET | `/api/events/{id}/tickets` | — | Ticket types for event |
| GET | `/api/events/mine/list` | planner | My events |
| POST | `/api/events` | planner | Create event (starts as Draft) |
| PATCH | `/api/events/{id}` | owner | Update event |
| DELETE | `/api/events/{id}` | owner | Delete event |
| POST | `/api/events/{id}/tickets` | owner | Create ticket type |
| DELETE | `/api/events/{id}/tickets/{tid}` | owner | Delete ticket type |

### Favourites (`events/`)

| Method | Path | Auth | Purpose |
|--------|------|------|---------|
| GET | `/api/favourites` | — | All (event_id, visitor_id) pairs for counts |
| POST | `/api/favourites/{event_id}/toggle?visitor_id=` | optional | Toggle favourite |

### Tickets (`events/` + `finance/`)

| Method | Path | Auth | Purpose |
|--------|------|------|---------|
| POST | `/api/tickets/purchase` | — | Purchase ticket (guest allowed) |
| GET | `/api/tickets/mine` | user | My bookings |

### Creator (`creator/`)

| Method | Path | Auth | Purpose |
|--------|------|------|---------|
| GET | `/api/creator/settings` | user | Get creator settings |
| PUT | `/api/creator/settings` | user | Save creator settings |
| GET | `/api/creator/payouts` | user | List payout requests |
| POST | `/api/creator/payouts` | user | Request payout |
| POST | `/api/creator/checkins` | planner | Validate booking code |
| GET | `/api/creator/checkins/count` | user | My check-in count |
| GET/PUT | `/api/creator/artist` | user | Artist profile |
| GET/POST | `/api/creator/livestreams` | user | Livestreams |
| DELETE | `/api/creator/livestreams/{id}` | owner | Delete stream |
| POST | `/api/creator/wallet/ensure` | user | Ensure wallet row exists |
| GET | `/api/creator/wallet/transactions` | user | Wallet history |

### Venues (`venues/`)

| Method | Path | Auth | Purpose |
|--------|------|------|---------|
| GET | `/api/centers` | — | List approved centers |
| GET | `/api/centers/mine` | user | My venue |
| POST | `/api/centers` | user | Register venue |
| PATCH | `/api/centers/mine` | user | Edit my venue |

### Vendors (`vendors/`)

| Method | Path | Auth | Purpose |
|--------|------|------|---------|
| GET | `/api/vendors` | — | List vendors (`?category=`) |
| POST | `/api/vendors/applications` | user | Apply as vendor |
| POST | `/api/vendors/{id}/enquiries` | — | Send enquiry |

### Admin (`misc/`)

| Method | Path | Auth | Purpose |
|--------|------|------|---------|
| GET | `/api/admin/stats` | admin | Overview stats |
| PATCH | `/api/admin/users/{id}/status` | admin | Change account status |
| PATCH | `/api/admin/users/{id}/role` | admin | Change role |
| PATCH | `/api/admin/events/{id}/status` | admin | Moderate event |
| PATCH | `/api/admin/centers/{id}/status` | admin | Moderate center |
| PATCH | `/api/admin/settings/commission` | admin | Set commission % |

### Misc (`misc/`)

| Method | Path | Auth | Purpose |
|--------|------|------|---------|
| GET | `/api/notifications` | user | My notifications |
| PATCH | `/api/notifications/{id}/read` | user | Mark one read |
| POST | `/api/notifications/read-all` | user | Mark all read |
| GET/POST | `/api/safety-reports` | user | Safety reports |
| GET/POST | `/api/sponsorships` | user | Sponsorship requests |
| GET/POST | `/api/affiliate` | user | Affiliate links |

**Interactive docs:** `http://localhost:8000/api/docs`

---

## Data model

```
profiles ─────┬─── creator_settings (1:1)
              ├─── artist_profiles  (1:1)
              ├─── creator_events   (1:N) ──── ticket_types (1:N)
              │                             └─── transactions (N:1)
              ├─── event_centers    (1:N)
              ├─── vendors          (1:N) ──── vendor_enquiries (1:N)
              ├─── vendor_applications (1:N)
              ├─── payout_requests  (1:N)
              ├─── creator_checkins (1:N)
              ├─── livestreams      (1:N)
              ├─── sponsorship_requests (1:N)
              ├─── affiliate_links  (1:N)
              ├─── wallet_accounts  (1:1)
              ├─── wallet_transactions (1:N)
              ├─── payment_methods  (1:N)
              ├─── event_tickets    (1:N)
              ├─── user_notifications (1:N)
              └─── safety_reports   (1:N)
```

All UUIDs are generated Python-side (`uuid.uuid4`). All `created_at`/`updated_at` are `timestamptz` with `now()` server defaults.

---

## Authentication

### Flow

```
1. Client POSTs /api/auth/register or /api/auth/login
2. Server hashes/verifies password with bcrypt
3. Server returns { access_token, token_type, expires_in, user }
4. Client stores token in localStorage: "ph-eventz-token"
5. Client sends Authorization: Bearer <token> on subsequent requests
6. FastAPI decodes JWT, loads Profile, attaches to request via Depends
```

### Roles

| Role | Created via | Initial status |
|------|------------|---------------|
| `visitor` | Public sign-up | active |
| `planner` | Planner register | pending (needs admin approval) |
| `event_center` | Center register | pending |
| `admin` | Manual DB update | active |

### Dependencies in code

```python
from core.deps import CurrentUser, PlannerUser, AdminUser

@router.get("/hello")
async def hello(user: CurrentUser):
    return {"email": user.email}

@router.post("/admin-only")
async def admin_thing(admin: AdminUser):
    ...
```

- `CurrentUser` → any authenticated & active user
- `PlannerUser` → `role=planner` or `admin`
- `AdminUser` → `role=admin`

---

## Adding a new app

Following Django conventions, add a new folder at the repo root:

```bash
mkdir myapp
touch myapp/{__init__,models,schemas,services,views,urls}.py
```

Example — `myapp/models.py`:

```python
import uuid
from sqlalchemy import ForeignKey, String, Uuid
from sqlalchemy.orm import Mapped, mapped_column

from core.db import Base


class MyThing(Base):
    __tablename__ = "my_things"

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    user_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("profiles.id", ondelete="CASCADE"),
        nullable=False,
    )
    name: Mapped[str] = mapped_column(String(120), nullable=False)
```

Then:

```bash
# 1. Register models with Base metadata
#    (import in migrations/env.py under "# Import all models")
alembic revision --autogenerate -m "add my_things"
alembic upgrade head

# 2. Wire the router
#    In main.py:
#      from myapp.urls import router as myapp_router
#      app.include_router(myapp_router)
```

---

## Deployment

### Option A — Docker

```dockerfile
FROM python:3.11-slim

WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

EXPOSE 8000
CMD ["gunicorn", "main:app", "-w", "4", "-k", "uvicorn.workers.UvicornWorker", \
     "-b", "0.0.0.0:8000", "--access-logfile", "-"]
```

```bash
docker build -t ph-eventz .
docker run -d --name ph-eventz -p 8000:8000 --env-file .env ph-eventz
```

### Option B — Fly.io

```bash
fly launch
fly postgres create --name pheventz-db
fly postgres attach pheventz-db
fly secrets set SECRET_KEY=$(openssl rand -hex 32)
fly deploy
```

### Option C — VPS + systemd

`/etc/systemd/system/ph-eventz.service`:

```ini
[Unit]
Description=PH EVENTZ
After=network.target postgresql.service

[Service]
User=www-data
WorkingDirectory=/srv/ph-eventz
EnvironmentFile=/srv/ph-eventz/.env
ExecStart=/srv/ph-eventz/.venv/bin/gunicorn main:app \
    -w 4 -k uvicorn.workers.UvicornWorker -b 127.0.0.1:8000
Restart=always

[Install]
WantedBy=multi-user.target
```

Then put Nginx in front for TLS and static file caching:

```nginx
location /static/ {
    alias /srv/ph-eventz/web/static/;
    expires 30d;
    add_header Cache-Control "public, immutable";
}

location / {
    proxy_pass http://127.0.0.1:8000;
    proxy_set_header Host $host;
    proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
    proxy_set_header X-Forwarded-Proto $scheme;
}
```

---

## Troubleshooting

| Symptom | Fix |
|---------|-----|
| `asyncpg.InvalidPasswordError` | Check `DATABASE_URL` — password must be URL-encoded |
| `alembic: Can't locate revision identified by '...'` | `alembic stamp head` if you're adopting an existing DB |
| `ModuleNotFoundError: No module named 'users'` | Run from repo root; app dirs are top-level packages |
| `Address already in use` | Kill previous uvicorn: `lsof -ti:8000 \| xargs kill` |
| `check_in_ticket` always returns "not found" | Ensure `transactions.payment_status = 'successful'` (not `'paid'`) |
| Login fails after signup | Planners/centers need admin approval before they can log in |
| Dark mode flashes white | The inline `<script>` in `base.html` runs before CSS — check browser localStorage |

---

## Roadmap

- [ ] MVP-1: discovery + auth (current)
- [ ] MVP-2: venues, planners, vendors
- [ ] MVP-3: creator tools, payouts, QR scanner
- [ ] MVP-4: admin dashboard, wallet, notifications
- [ ] Payment integration (Paystack / Flutterwave)
- [ ] Pidgin string coverage beyond hero
- [ ] Email notifications (Resend / Postmark)
- [ ] Image uploads (S3 / Cloudflare R2)
- [ ] Test suite (pytest + httpx)
- [ ] CI/CD (GitHub Actions)
- [ ] PWA (offline-first)
- [ ] i18n: Yoruba, Igbo, Hausa

---

## License

MIT — see [LICENSE](LICENSE).

## Contact

- Email: `Pheventz001@gmail.com`
- Phone: `09135678832`
- Location: Port Harcourt, Rivers State, Nigeria