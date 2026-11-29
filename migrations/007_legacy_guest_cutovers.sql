-- One-time guest ownership conversion. Retain records after session expiry.
CREATE TABLE IF NOT EXISTS legacy_guest_cutovers (
    actor_hash VARCHAR(64) PRIMARY KEY,
    consumed_at BIGINT NOT NULL
);
INSERT INTO commerce_schema_versions(version) VALUES (7) ON CONFLICT DO NOTHING;
