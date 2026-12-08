# Wiremit Transfers API

Candidate: Panashe Muguhu  
Focus: Backend API, validation, and automated tests

A small USD transfers service for the Wiremit Graduate Trainee engineering practical. Docker Compose runs PostgreSQL; a zero-setup local run uses SQLite. The server and application logic use Python's standard library. PostgreSQL support uses psycopg.

## Business rules

- Amounts are USD 10.00 through USD 1,000.00, inclusive, with at most two decimal places.
- The fee is 3%, rounded to cents using half-up rounding, with a USD 2.00 minimum.
- Total is amount plus fee. New transfers start as PENDING.
- The API checks recipient ownership, and a composite foreign key enforces it in the database.
- Money values are returned as decimal strings to preserve cents in JSON.

## Run locally with SQLite

Requires Python 3.10 or newer. No packages are needed for this path.

    $env:DATABASE_URL = "sqlite:///./data/wiremit.db"
    python server.py

The service initializes its schema and sample data on startup, then listens at http://localhost:8000.

## Run with PostgreSQL and Docker

Requires Docker Compose. Copy .env.example to .env, replace the local placeholder password, and run:

    Copy-Item .env.example .env
    docker compose up --build

Compose starts PostgreSQL, loads schema.sql and sample_data.sql into a new volume, then starts the API after the database is healthy. Stop with Ctrl+C. Remove the local database volume only when you intend to delete its data.

## Tests

Run the built-in test suite with:

    python -m unittest discover -s tests -v

The tests cover the fee examples, rounding, health, successful creation, invalid input, recipient ownership, lookup, cancellation conflicts, status filtering, and an HTTP request. GitHub Actions runs them on every push and pull request.

## API

All responses use JSON. Errors contain an error field.

- GET /health returns status ok when the database is reachable and 503 otherwise.
- POST /transfers accepts customerId, recipientId, and amount; validates ownership and range; creates a PENDING transfer (201).
- GET /transfers/{id} returns a transfer or 404.
- PATCH /transfers/{id}/cancel cancels a PENDING transfer or returns 409 for another state.
- GET /customers/{id}/transfers lists newest first and accepts an optional status filter.

Use sample customer CUST-001 and recipient RCPT-001 for a demo create request. An invalid amount such as 9.99 returns 400.

## Database and demo

schema.sql defines customers, recipients, transfers, constraints, and indexes. sample_data.sql adds 3 customers, 4 recipients, and 10 transfers with mixed statuses and dates; CUST-003 has no transfers. queries.sql contains the three requested PostgreSQL queries. “Never sent” means no transfer record exists, regardless of status. The monthly query uses the database server's current calendar month.

For the virtual demo, start from this README, check health, create a valid transfer, try an invalid one, cancel a transfer, and show the three query results. Explain one decision you are proud of and one improvement you would make.

## Next steps

For production I would add authentication and authorization, idempotency keys, structured logging, migrations, rate limiting, payment-provider integration, PostgreSQL integration tests, and deployment monitoring.
