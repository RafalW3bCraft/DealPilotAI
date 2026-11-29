CREATE TABLE IF NOT EXISTS flagsmith_experiment_attempts (
    identity_hash VARCHAR(64) NOT NULL,
    scope VARCHAR(64) NOT NULL,
    variant VARCHAR(32) NOT NULL CHECK (variant IN ('control', 'transparent_budget')),
    token_hash VARCHAR(64) NOT NULL,
    created_at DOUBLE PRECISION NOT NULL,
    expires_at DOUBLE PRECISION NOT NULL,
    exposure VARCHAR(32) NOT NULL CHECK (exposure IN ('NONE', 'CLAIMED', 'SUBMITTED', 'UNCONFIRMED')),
    conversion VARCHAR(32) NOT NULL CHECK (conversion IN ('NONE', 'CLAIMED', 'SUBMITTED', 'UNCONFIRMED')),
    quote_hash VARCHAR(64),
    PRIMARY KEY (identity_hash, scope),
    CONSTRAINT uq_flagsmith_exposure_token UNIQUE (token_hash)
)
