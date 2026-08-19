# STRIPES POS

Multi-tenant, offline-first POS for Kenyan businesses. Web + mobile apps sharing one FastAPI/PostgreSQL backend.

## Status: Phase 1 of 10 — Foundation

Built so far:
- Project scaffold, Docker Compose, Postgres
- Multi-tenant schema: `businesses`, `branches`, `users`, `audit_logs` + Postgres Row-Level Security
- JWT auth (access + refresh), bcrypt password hashing
- Role-based access control (owner / manager / cashier) enforced server-side
- Business signup, login, staff user & branch management endpoints
- Automated tests for auth + RBAC

Not yet built (upcoming phases, in order):
2. Products, categories, suppliers
3. Inventory: stock levels, receiving, adjustments, low-stock alerts, movement history
4. POS sale flow: cart, discounts, hold/resume, refunds/voids
5. Payments: cash/card/credit ledger
6. M-Pesa Daraja: STK push, callback handling, timeout/failure states
7. Reports: sales/profit/stock valuation/cashier performance + CSV/PDF export
8. Offline sync: IndexedDB outbox (web), idempotent push/pull API
9. React web POS UI
10. React Native (Expo) mobile app + SQLite offline store

## Quick start (Phase 1)

```bash
cp .env.example .env
# edit .env — set real JWT_SECRET_KEY and Postgres password

docker compose up --build
```

Backend runs at `http://localhost:8000`, interactive API docs at `http://localhost:8000/docs`.

### Try it

```bash
# 1. Create a business + owner account
curl -X POST http://localhost:8000/api/v1/auth/signup \
  -H "Content-Type: application/json" \
  -d '{"business_name":"Mama Njeri Shop","owner_name":"Njeri","owner_phone":"0712345678","owner_password":"strongpass123"}'

# 2. Log in
curl -X POST http://localhost:8000/api/v1/auth/login \
  -H "Content-Type: application/json" \
  -d '{"phone":"0712345678","password":"strongpass123"}'

# 3. Use the access_token from step 2 to create a cashier
curl -X POST http://localhost:8000/api/v1/users \
  -H "Authorization: Bearer <access_token>" -H "Content-Type: application/json" \
  -d '{"name":"Cashier Jane","phone":"0798765432","password":"cashierpass1","role":"cashier"}'
```

### Running tests

Requires a throwaway Postgres database (tests create/drop tables per run):

```bash
cd backend
pip install -r requirements.txt
export TEST_DATABASE_URL=postgresql+psycopg2://stripes:pass@localhost:5432/stripes_pos_test
pytest -v
```

### Applying migrations manually (outside Docker)

```bash
cd backend
alembic upgrade head
```

## Security notes for this phase

- Tenant isolation is enforced twice: every query filters by the caller's `business_id` from their JWT (app layer), and Postgres Row-Level Security blocks cross-tenant rows even if a query forgets that filter (DB layer).
- M-Pesa credentials are not yet wired up (Phase 6) but `.env.example` already isolates them to backend-only config — they will never ship in any frontend bundle.
- Passwords are bcrypt-hashed; JWTs are short-lived (30 min access / 14 day refresh).
- Financial-record deletion is disallowed by design — Phase 4/5 will add void/refund status transitions instead of DELETE endpoints, plus a DB trigger blocking hard deletes on `sales`/`payments`.

## Repo layout

```
stripes-pos/
├── backend/
│   ├── app/
│   │   ├── api/v1/       # route handlers
│   │   ├── core/         # config, db session, security, auth deps
│   │   ├── models/       # SQLAlchemy models
│   │   ├── schemas/      # Pydantic request/response models
│   │   └── services/     # business logic (Daraja client, reports, etc. — upcoming)
│   ├── alembic/          # migrations
│   └── tests/
├── web/                  # React + TS + Tailwind (Phase 9)
├── mobile/               # Expo React Native (Phase 10)
├── docker-compose.yml
└── .env.example
```
