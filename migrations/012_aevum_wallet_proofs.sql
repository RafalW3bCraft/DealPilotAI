-- Independent optional wallet-proof schema v1; not platform migration 12.
-- No platform account, catalog, inventory or payment state is changed.
CREATE TABLE aevum_wallet_schema (
  version INTEGER PRIMARY KEY CHECK (version = 1),
  checksum VARCHAR(64) NOT NULL
);
CREATE TABLE aevum_wallet_challenges (
  id VARCHAR(32) PRIMARY KEY,
  actor VARCHAR(64) NOT NULL,
  session_hash VARCHAR(64) NOT NULL,
  order_reference VARCHAR(160) NOT NULL,
  terms_hash VARCHAR(64) NOT NULL,
  origin VARCHAR(255) NOT NULL,
  address VARCHAR(42) NOT NULL,
  nonce VARCHAR(32) NOT NULL UNIQUE,
  message TEXT NOT NULL,
  issued_at BIGINT NOT NULL,
  expires_at BIGINT NOT NULL CHECK (expires_at = issued_at + 300),
  consumed_at BIGINT,
  revoked_at BIGINT,
  signature VARCHAR(132),
  CHECK ((consumed_at IS NULL AND signature IS NULL) OR
         (consumed_at >= issued_at AND consumed_at < expires_at AND signature IS NOT NULL)),
  CHECK (revoked_at IS NULL OR revoked_at >= issued_at)
);
CREATE INDEX ix_aevum_wallet_actor ON aevum_wallet_challenges(actor, expires_at);
