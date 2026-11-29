CREATE TABLE IF NOT EXISTS affiliate_offers (
    asin VARCHAR(10) PRIMARY KEY,
    payload JSON NOT NULL,
    expires_at BIGINT NOT NULL,
    CHECK (expires_at > 0)
);
CREATE INDEX IF NOT EXISTS ix_affiliate_offers_expiry ON affiliate_offers(expires_at);
CREATE TABLE IF NOT EXISTS affiliate_refresh (
    id VARCHAR(16) PRIMARY KEY,
    owner VARCHAR(32),
    lease_until BIGINT NOT NULL,
    next_run BIGINT NOT NULL,
    last_success BIGINT,
    ai_window_start BIGINT NOT NULL DEFAULT 0,
    ai_requests BIGINT NOT NULL DEFAULT 0,
    last_status VARCHAR(32) NOT NULL,
    CHECK (ai_requests BETWEEN 0 AND 5)
);
