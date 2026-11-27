-- Additive. Run before enabling database browser sessions in a hosted profile.
CREATE TABLE IF NOT EXISTS browser_sessions (
    token_hash VARCHAR(64) PRIMARY KEY,
    payload TEXT NOT NULL,
    version BIGINT NOT NULL,
    expires_at BIGINT NOT NULL
);
CREATE INDEX IF NOT EXISTS ix_browser_sessions_expires_at ON browser_sessions(expires_at);
INSERT INTO commerce_schema_versions(version) VALUES (3) ON CONFLICT DO NOTHING;
