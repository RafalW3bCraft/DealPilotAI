-- Optional site consent for a single fixed-quote budget check. Apply explicitly.
CREATE TABLE terminal3_quote_consents (
    quote_id VARCHAR(32) PRIMARY KEY,
    organization_id VARCHAR(64) NOT NULL,
    shopper_actor VARCHAR(64) NOT NULL,
    commitment VARCHAR(64) NOT NULL CHECK (commitment ~ '^[a-f0-9]{64}$'),
    agent_did VARCHAR(48) NOT NULL CHECK (agent_did ~ '^did:t3n:[a-f0-9]{40}$'),
    consented_at BIGINT NOT NULL CHECK (consented_at >= 0),
    expires_at BIGINT NOT NULL CHECK (expires_at > consented_at AND expires_at - consented_at <= 3600),
    revoked_at BIGINT CHECK (revoked_at >= consented_at),
    FOREIGN KEY (quote_id, organization_id, shopper_actor)
        REFERENCES tenant_goods_quotes(id, organization_id, shopper_actor)
);
