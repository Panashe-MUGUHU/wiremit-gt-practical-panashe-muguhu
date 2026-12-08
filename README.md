# Wiremit Transfers API

**Candidate:** Panashe Muguhu  
**Focus:** Backend API, validation, and automated tests

A small USD transfers service built for the Wiremit Graduate Trainee engineering practical. It uses PostgreSQL in Docker Compose and SQLite for a zero-setup local run. The HTTP server and application logic use Python's standard library; PostgreSQL support uses `psycopg`. A responsive browser dashboard is served at the site root alongside the JSON API.

## Business rules

- A transfer amount is USD 10.00 through USD 1,000.00, inclusive, with at most two decimal places.
- The fee is 3% of the amount, rounded to cents using half-up rounding, with a USD 2.00 minimum.
- The total is the amount plus the fee. New transfers start as `PENDING`.
- A recipient belongs to exactly one customer. The API validates ownership and the database enforces it with a composite foreign key.
- Transfer amounts are returned as decimal strings so JSON consumers do not lose cents to floating-point conversion.
- “Never sent a transfer” means no transfer record exists for that customer, regardless of status.

## Run locally with SQLite

Requires Python 3.10 or newer. No packages are needed for this path.

```powershell
$env:DATABASE_URL = "sqlite:///./data/wiremit.db"
python server.py
```

The server initializes the schema and sample records on startup, then listens at `http://localhost:8000`. Open that URL to view the transfer dashboard, or use `/health` and the API routes below. The dashboard can switch customers, filter transfer statuses, create transfers, and cancel pending transfers.

The local UI opens with a demo sign-in. Use `panashe@wiremit.demo` and `wiremit-demo`. The sidebar switches between Transfers, Recipients, and Reports; the profile controls sign out. This login is a front-end demo only: the API does not authenticate users, so do not use real credentials or expose it with real customer data.

## Run with PostgreSQL and Docker

Requires Docker Compose. Copy the example environment file, replace its local placeholder password, then start the service:

```powershell
Copy-Item .env.example .env
docker compose up --build
```

Compose starts PostgreSQL, loads `schema.sql` and `sample_data.sql` into a new database volume, and starts the API after the database is healthy. The API is available at `http://localhost:8000`. To stop it, press Ctrl+C; use `docker compose down -v` only when you want to remove the local database volume and its data.

## Tests

The automated tests use Python's built-in test runner and a temporary SQLite database:

```powershell
python -m unittest discover -s tests -v
```

The tests cover the five fee examples from the brief, fee rounding, health, successful transfer creation, invalid amount, recipient ownership, transfer lookup, cancellation conflicts, and the customer status filter. GitHub Actions runs them on every push and pull request.

## API

All responses use JSON. Errors have the shape `{"error":"..."}`.

| Method and path | Behavior |
|---|---|
| `GET /health` | Returns `{"status":"ok"}` when the database is reachable; returns 503 when it is unavailable. |
| `POST /transfers` | Body: `customerId`, `recipientId`, `amount`. Validates input and ownership, computes fee and total, and creates a pending transfer (201). |
| `GET /transfers/{id}` | Returns one transfer (200) or 404. |
| `PATCH /transfers/{id}/cancel` | Cancels a pending transfer (200); returns 409 for a transfer in another state. |
| `GET /customers/{id}/transfers` | Lists newest first; optional `?status=PENDING` filter. |

Example create request using the sample records:

```powershell
Invoke-RestMethod -Method Post -Uri http://localhost:8000/transfers `
  -ContentType 'application/json' `
  -Body '{"customerId":"CUST-001","recipientId":"RCPT-001","amount":100.00}'
```

An amount below 10 or above 1,000 returns 400 with a clear message. For request JSON, `amount` may be a number or a decimal string.

## Database files

- `schema.sql` defines customers, recipients, transfers, constraints, and indexes.
- `sample_data.sql` adds 3 customers, 4 recipients, and 10 transfers with mixed statuses and dates. `CUST-003` has no transfers for query (c).
- `queries.sql` contains the three requested PostgreSQL queries. Query (b) uses the database server's current calendar month.

## Practical demo checklist

1. Start the service from scratch using one of the run instructions above.
2. Call `GET /health`, create a valid transfer, and repeat with an invalid amount.
3. Cancel the new pending transfer, then try cancelling it again to show the 409 response.
4. Run the three statements in `queries.sql` against the database.
5. Explain one design decision and one improvement you would make with more time.

## Next steps

For a production service, I would add authentication and authorization, idempotency keys, structured logging, database migrations, rate limiting, and a payment-provider integration. I would also add PostgreSQL-backed integration tests and deployment monitoring.
