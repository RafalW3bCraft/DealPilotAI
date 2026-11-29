CREATE TABLE IF NOT EXISTS request_windows (
    key_hash VARCHAR(64) NOT NULL,
    window_start BIGINT NOT NULL,
    count BIGINT NOT NULL,
    expires_at BIGINT NOT NULL,
    PRIMARY KEY (key_hash, window_start)
);
CREATE INDEX IF NOT EXISTS ix_request_windows_expires_at ON request_windows(expires_at);
INSERT INTO commerce_schema_versions(version) VALUES (4) ON CONFLICT DO NOTHING;
