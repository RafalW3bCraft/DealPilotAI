-- Additive migration: preserve all quote, capture and PayPal event records.
CREATE TABLE IF NOT EXISTS commerce_schema_versions (
    version INTEGER PRIMARY KEY,
    applied_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
ALTER TABLE checkout_attempts ADD COLUMN IF NOT EXISTS fulfillment_status VARCHAR(24) NOT NULL DEFAULT 'UNFULFILLED';
CREATE TABLE IF NOT EXISTS inventory_balances (
    sku VARCHAR(64) PRIMARY KEY,
    available INTEGER NOT NULL CHECK (available >= 0)
);
CREATE TABLE IF NOT EXISTS inventory_reservations (
    attempt_id INTEGER NOT NULL REFERENCES checkout_attempts(id),
    sku VARCHAR(64) NOT NULL REFERENCES inventory_balances(sku),
    quantity INTEGER NOT NULL CHECK (quantity > 0),
    state VARCHAR(16) NOT NULL DEFAULT 'held',
    PRIMARY KEY (attempt_id, sku)
);
INSERT INTO commerce_schema_versions(version) VALUES (1),(2) ON CONFLICT DO NOTHING;
