-- Shared schema for PostgreSQL and SQLite.
CREATE TABLE IF NOT EXISTS customers (
    id TEXT PRIMARY KEY,
    full_name TEXT NOT NULL,
    email TEXT NOT NULL UNIQUE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS recipients (
    id TEXT PRIMARY KEY,
    customer_id TEXT NOT NULL REFERENCES customers(id) ON DELETE CASCADE,
    full_name TEXT NOT NULL,
    email TEXT NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    UNIQUE (customer_id, email),
    UNIQUE (id, customer_id)
);

CREATE TABLE IF NOT EXISTS transfers (
    id TEXT PRIMARY KEY,
    customer_id TEXT NOT NULL REFERENCES customers(id),
    recipient_id TEXT NOT NULL,
    amount NUMERIC(10, 2) NOT NULL CHECK (amount >= 10.00 AND amount <= 1000.00),
    fee NUMERIC(10, 2) NOT NULL CHECK (fee >= 2.00),
    total NUMERIC(10, 2) NOT NULL CHECK (total = amount + fee),
    status TEXT NOT NULL CHECK (status IN ('PENDING', 'PAID', 'FAILED', 'CANCELLED')),
    created_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (recipient_id, customer_id)
        REFERENCES recipients(id, customer_id)
);

CREATE INDEX IF NOT EXISTS idx_transfers_customer_created
    ON transfers(customer_id, created_at DESC);
CREATE INDEX IF NOT EXISTS idx_transfers_status_created
    ON transfers(status, created_at);
