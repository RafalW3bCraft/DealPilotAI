-- Explicit, additive PostgreSQL migration. Run only through migrate_escrow().
-- No SQLite data is imported. Irreversible once grants/attempts exist: retain
-- these records, freeze dispatch, reconcile and use a forward repair migration.
CREATE TABLE @schema.telegraph_escrow_grants (
    id TEXT COLLATE "C" PRIMARY KEY,
    actor TEXT COLLATE "C" NOT NULL,
    merchant TEXT COLLATE "C" NOT NULL,
    workflow TEXT COLLATE "C" NOT NULL,
    account_ref TEXT COLLATE "C" NOT NULL,
    expires BIGINT NOT NULL CHECK (expires > 0),
    budget BIGINT NOT NULL CHECK (budget > 0 AND budget <= 50000),
    held BIGINT NOT NULL DEFAULT 0 CHECK (held >= 0 AND held <= budget),
    revoked INTEGER NOT NULL DEFAULT 0 CHECK (revoked IN (0, 1)),
    credential_id TEXT COLLATE "C",
    intent TEXT COLLATE "C" NOT NULL CHECK (intent IN ('CRYPTO_PRICE_USD', 'SHIP_RATE_ETA_GENERAL')),
    UNIQUE (id, actor, merchant)
);
CREATE TABLE @schema.telegraph_escrow_attempts (
    id TEXT COLLATE "C" PRIMARY KEY,
    grant_id TEXT COLLATE "C" NOT NULL,
    actor TEXT COLLATE "C" NOT NULL,
    merchant TEXT COLLATE "C" NOT NULL,
    request_key TEXT COLLATE "C" NOT NULL,
    digest TEXT COLLATE "C" NOT NULL CHECK (digest ~ '^[0-9a-f]{64}$'),
    amount BIGINT NOT NULL CONSTRAINT telegraph_escrow_attempt_amount CHECK (amount > 0 AND amount <= 50000),
    state TEXT COLLATE "C" NOT NULL CHECK (state IN ('reserved', 'dispatching', 'review')),
    created_at BIGINT NOT NULL CHECK (created_at >= 0),
    updated_at BIGINT NOT NULL CHECK (updated_at >= created_at),
    request_json TEXT,
    job_id TEXT COLLATE "C" UNIQUE,
    FOREIGN KEY (grant_id, actor, merchant) REFERENCES @schema.telegraph_escrow_grants (id, actor, merchant),
    UNIQUE (actor, merchant, request_key)
);
CREATE TABLE @schema.telegraph_escrow_cancellations (
    attempt_id TEXT COLLATE "C" PRIMARY KEY REFERENCES @schema.telegraph_escrow_attempts (id),
    cancelled_at BIGINT NOT NULL CHECK (cancelled_at >= 0)
);
CREATE TABLE @schema.telegraph_escrow_migration (
    version INTEGER PRIMARY KEY CHECK (version = 1),
    checksum TEXT NOT NULL CHECK (checksum ~ '^[0-9a-f]{64}$'),
    schema_sha256 TEXT NOT NULL CHECK (schema_sha256 ~ '^[0-9a-f]{64}$')
);
CREATE FUNCTION @schema.telegraph_escrow_guard() RETURNS trigger
LANGUAGE plpgsql SET search_path = pg_catalog AS $$
BEGIN
    IF TG_OP IN ('DELETE', 'TRUNCATE') OR
       TG_TABLE_NAME IN ('telegraph_escrow_cancellations', 'telegraph_escrow_migration') THEN
        RAISE EXCEPTION 'Escrow history is immutable';
    END IF;
    IF TG_TABLE_NAME = 'telegraph_escrow_grants' THEN
        IF ROW(NEW.id, NEW.actor, NEW.merchant, NEW.workflow, NEW.account_ref,
               NEW.expires, NEW.budget, NEW.credential_id, NEW.intent)
           IS DISTINCT FROM
           ROW(OLD.id, OLD.actor, OLD.merchant, OLD.workflow, OLD.account_ref,
               OLD.expires, OLD.budget, OLD.credential_id, OLD.intent)
           OR NEW.revoked < OLD.revoked THEN
            RAISE EXCEPTION 'Escrow authority is immutable';
        END IF;
    ELSE
        IF ROW(NEW.id, NEW.grant_id, NEW.actor, NEW.merchant, NEW.request_key,
               NEW.digest, NEW.amount, NEW.created_at, NEW.request_json)
           IS DISTINCT FROM
           ROW(OLD.id, OLD.grant_id, OLD.actor, OLD.merchant, OLD.request_key,
               OLD.digest, OLD.amount, OLD.created_at, OLD.request_json)
           OR NEW.updated_at < OLD.updated_at
           OR NOT ((OLD.state = 'reserved' AND NEW.state = 'dispatching' AND NEW.job_id IS NULL)
                OR (OLD.state = 'dispatching' AND NEW.state = 'review')) THEN
            RAISE EXCEPTION 'Invalid escrow transition';
        END IF;
    END IF;
    RETURN NEW;
END $$;
CREATE TRIGGER telegraph_escrow_grants_immutable
BEFORE UPDATE OR DELETE ON @schema.telegraph_escrow_grants
FOR EACH ROW EXECUTE FUNCTION @schema.telegraph_escrow_guard();
CREATE TRIGGER telegraph_escrow_attempts_immutable
BEFORE UPDATE OR DELETE ON @schema.telegraph_escrow_attempts
FOR EACH ROW EXECUTE FUNCTION @schema.telegraph_escrow_guard();
CREATE TRIGGER telegraph_escrow_cancellations_immutable
BEFORE UPDATE OR DELETE ON @schema.telegraph_escrow_cancellations
FOR EACH ROW EXECUTE FUNCTION @schema.telegraph_escrow_guard();
CREATE TRIGGER telegraph_escrow_migration_immutable
BEFORE UPDATE OR DELETE ON @schema.telegraph_escrow_migration
FOR EACH ROW EXECUTE FUNCTION @schema.telegraph_escrow_guard();
CREATE TRIGGER telegraph_escrow_grants_no_truncate
BEFORE TRUNCATE ON @schema.telegraph_escrow_grants
FOR EACH STATEMENT EXECUTE FUNCTION @schema.telegraph_escrow_guard();
CREATE TRIGGER telegraph_escrow_attempts_no_truncate
BEFORE TRUNCATE ON @schema.telegraph_escrow_attempts
FOR EACH STATEMENT EXECUTE FUNCTION @schema.telegraph_escrow_guard();
CREATE TRIGGER telegraph_escrow_cancellations_no_truncate
BEFORE TRUNCATE ON @schema.telegraph_escrow_cancellations
FOR EACH STATEMENT EXECUTE FUNCTION @schema.telegraph_escrow_guard();
CREATE TRIGGER telegraph_escrow_migration_no_truncate
BEFORE TRUNCATE ON @schema.telegraph_escrow_migration
FOR EACH STATEMENT EXECUTE FUNCTION @schema.telegraph_escrow_guard();
REVOKE ALL ON @schema.telegraph_escrow_grants, @schema.telegraph_escrow_attempts,
    @schema.telegraph_escrow_cancellations, @schema.telegraph_escrow_migration FROM PUBLIC;
REVOKE ALL ON FUNCTION @schema.telegraph_escrow_guard() FROM PUBLIC;
