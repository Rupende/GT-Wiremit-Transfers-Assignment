# Wiremit Transfer Service

REST API for creating, retrieving, and cancelling customer transfers, with a
transparent fee breakdown, three analytical SQL queries, and a small web UI.

---

## 1. Overview

Customers send money to their own recipients. Each transfer is charged a 3% fee
with a **USD 2.00 minimum**, calculated with exact `Decimal` arithmetic and
`ROUND_HALF_EVEN` (banker's) rounding. Transfers start as `PENDING` and can be
cancelled while pending.

The project focuses on the backend and data layer — clean schema, precise money
handling, and a fully tested API — rather than frontend polish. A minimal
HTML+JS page at `GET /` exercises the API end-to-end.

---

## 2. Tech Stack

| Layer | Choice |
|---|---|
| Language | Python 3.12 |
| Framework | Flask 3.0 |
| ORM | SQLAlchemy 2.0 (via Flask-SQLAlchemy) |
| Database | PostgreSQL |
| Tests | Pytest 8 |
| Container | Docker + Docker Compose |
| CI | GitHub Actions |

---

## 3. Prerequisites

- **Docker** (recommended), **or** locally:
  - Python 3.12+
  - PostgreSQL 14+
  - `psql` command-line tool

---

## 4. Setup Instructions

### Option A — Local (no Docker)

```bash
pip install -r requirements.txt

psql -U postgres -c "CREATE USER wiremit WITH PASSWORD 'wiremit';"
psql -U postgres -c "CREATE DATABASE wiremit OWNER wiremit;"
psql -U postgres -c "CREATE DATABASE wiremit_test OWNER wiremit;"

psql -U wiremit -d wiremit -f db/schema.sql
psql -U wiremit -d wiremit_test -f db/schema.sql

flask --app app run


### Option B — Docker 

```bash
cp .env.example .env
docker compose up --build
```

Then open:

- API: http://localhost:5000
- Health: http://localhost:5000/health
- Web UI: http://localhost:5000/

The schema and seed data load automatically on first container start. If you
edit `db/schema.sql` afterwards, run `docker compose down -v && docker
compose up --build` to wipe the volume and reinitialize.

```

### Run tests

```bash
pytest -v
```

55 tests, ~2s. Each test runs against `wiremit_test` with a fixture that wipes
and re-seeds the DB first, so tests are independent of order.

---

## 5. Assumptions

1. **`ROUND_HALF_EVEN` (banker's rounding)** for fees — standard for financial
   amounts because it avoids upward bias on exact-half cases.
2. **Money is `Decimal` in Python, `NUMERIC(12,2)` in Postgres, and a string in
   JSON.** Floats can't represent `0.10` exactly, so they never touch amounts.
   Strings preserve precision through JSON.
3. **Query 2 counts only `COMPLETED` transfers.** Pending money hasn't moved;
   cancelled money never will. To include all statuses, drop the
   `WHERE t.status = 'COMPLETED'` line.
4. **Recipient ownership is enforced per-transfer.** `POST /transfers` rejects
   any `recipientId` that doesn't belong to the given `customerId`.



---

## 6. The Fee Calculation

**The bug:** The original fee code used the equality operator (`==`) instead of
assignment (`=`) when applying the minimum fee:

```python
if fee < 2:
    fee == 2   # comparison, not assignment — fee is never updated
```

Small transfers were charged a fee below $2.00, silently undercharging every
transfer under the threshold.

**The fix:** Corrected the assignment and applied the minimum **before**
rounding, so a 3% value that rounds below $2.00 is still clamped:

```python
fee = max(amount * FEE_RATE, MIN_FEE)                 # minimum first
fee = fee.quantize(CENTS, rounding=ROUND_HALF_EVEN)   # then round
```

Unit tests prove the edge cases:

| Amount | Raw 3% | Expected fee | Why |
|---|---|---|---|
| $10.00 | $0.30 | **$2.00** | minimum dominates |
| $66.67 | $2.00 (rounded) | **$2.00** | boundary — 3% is right at the minimum |
| $100.00 | $3.00 | **$3.00** | 3% above minimum |
| $1000.00 | $30.00 | **$30.00** | max amount, 3% applies cleanly |

`tests/test_fees.py` covers 33 cases in total: valid ranges, boundaries,
non-numeric input, and float rejection.

---

## 7. What I Would Do Next (With More Time)

Given more time, I'd implement these to reach production quality:

**Database migrations (Alembic).** The schema is built from `schema.sql` with
`DROP TABLE IF EXISTS` at the top — fine for a fresh project, but destructive
against a live database. Alembic gives versioned migrations, rollback, and a
history of every schema change.

**Authentication (JWT).** Right now a caller passes `customerId` in the request
body and the API trusts it. Anyone who can reach the API can create or cancel
transfers as any customer. A JWT layer would let the server derive the customer
from the token, eliminating the need to trust the client.



---

## 8. Why I Focused on the Backend

The data layer is where correctness matters most in a payments API. A wrong fee
calculation, a broken schema constraint, or an unsupervised status transition
has real financial consequences. Frontend can be rebuilt; money can't.

That meant spending time on:

- `Decimal` arithmetic everywhere, with floats explicitly rejected.
- DB-level constraints (CHECK on status, `total = amount + fee`) as a second
  line of defense beyond application code.
- 55 tests covering every endpoint, every fee boundary, and every error path.
- A schema whose seed data is purpose-built to exercise the three required SQL
  queries.

The web UI is deliberately minimal — enough to demo the API without pretending
to be a product.

---

## API Quick Reference

| Method | Path | Purpose |
|---|---|---|
| GET | `/` | Web UI |
| GET | `/health` | DB connectivity check |
| POST | `/transfers` | Create a pending transfer |
| GET | `/transfers/{id}` | Fetch one |
| PATCH | `/transfers/{id}/cancel` | Cancel if still pending |
| GET | `/customers/{id}/transfers` | List, newest first, optional `?status=` |

Success: `{"data": ...}`. Errors: `{"error": "code", "message": "text"}`.
Money in responses is a string (`"3.00"`) to preserve precision.

```bash
curl -X POST http://localhost:5000/transfers \
  -H "Content-Type: application/json" \
  -d '{"customerId": 1, "recipientId": 1, "amount": "100.00"}'
```

```json
{
  "data": {
    "id": 13,
    "amount": "100.00",
    "fee": "3.00",
    "total": "103.00",
    "status": "PENDING",
    "customerId": 1,
    "recipientId": 1,
    "createdAt": "2026-12-11T10:04:00+00:00",
    "updatedAt": "2026-12-11T10:04:00+00:00"
  }
}
```

See `db/queries.sql` for the three analytical queries.