-- Optional, after 018. Disable callers on rollback and retain evidence for reconciliation.
-- One local request per consent. A NULL charge means the entire reservation is held.
CREATE TABLE terminal3_dispatch (
    quote_id VARCHAR(32) PRIMARY KEY REFERENCES terminal3_quote_consents(quote_id),
    request_id VARCHAR(32) UNIQUE NOT NULL CHECK (request_id ~ '^[a-f0-9]{32}$'),
    agent_did VARCHAR(48) NOT NULL CHECK (agent_did ~ '^did:t3n:[a-f0-9]{40}$'),
    commitment VARCHAR(64) NOT NULL CHECK (commitment ~ '^[a-f0-9]{64}$'),
    binding_digest VARCHAR(64) NOT NULL CHECK (binding_digest ~ '^[a-f0-9]{64}$'),
    claimed_at BIGINT NOT NULL CHECK (claimed_at >= 0),
    expires_at BIGINT NOT NULL CHECK (expires_at > claimed_at AND expires_at - claimed_at <= 3600),
    reserved BIGINT NOT NULL CHECK (reserved > 0),
    charged BIGINT CHECK (charged BETWEEN 0 AND reserved),
    evidence_digest VARCHAR(64) UNIQUE CHECK (evidence_digest ~ '^[a-f0-9]{64}$'),
    recorded_at BIGINT CHECK (recorded_at >= claimed_at),
    allowed BOOLEAN,
    CHECK ((charged IS NULL AND recorded_at IS NULL AND evidence_digest IS NULL AND allowed IS NULL)
        OR (charged IS NOT NULL AND recorded_at IS NOT NULL AND evidence_digest IS NOT NULL)),
    CHECK (allowed IS NULL OR recorded_at < expires_at)
);
CREATE UNIQUE INDEX terminal3_one_unresolved_check ON terminal3_dispatch(agent_did) WHERE charged IS NULL;
CREATE INDEX terminal3_dispatch_costs ON terminal3_dispatch(agent_did) INCLUDE (reserved, charged);
