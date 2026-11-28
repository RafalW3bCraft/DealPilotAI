-- Explicit, independent Aevum observation journal; no checkout settlement.
CREATE TABLE aevum_journal_migration (version INTEGER PRIMARY KEY, checksum TEXT NOT NULL);
CREATE TABLE aevum_journal_policy (
    epoch BIGINT PRIMARY KEY CHECK (epoch > 0),
    enabled BOOLEAN NOT NULL,
    min_confirmations BIGINT NOT NULL CHECK (min_confirmations > 0),
    policy_json TEXT NOT NULL
);
CREATE TABLE aevum_journal_head (
    singleton INTEGER PRIMARY KEY CHECK (singleton = 1),
    epoch BIGINT NOT NULL CHECK (epoch >= 0)
);
INSERT INTO aevum_journal_head(singleton, epoch) VALUES (1, 0);
CREATE TABLE aevum_journal_invoice (
    invoice_id TEXT PRIMARY KEY,
    business_reference TEXT NOT NULL UNIQUE,
    actor TEXT NOT NULL,
    invoice_json TEXT NOT NULL
);
CREATE TABLE aevum_journal_reservation (
    invoice_id TEXT PRIMARY KEY REFERENCES aevum_journal_invoice(invoice_id),
    policy_epoch BIGINT NOT NULL REFERENCES aevum_journal_policy(epoch),
    plan_json TEXT NOT NULL
);
CREATE TABLE aevum_journal_observation (
    invoice_id TEXT PRIMARY KEY REFERENCES aevum_journal_reservation(invoice_id),
    chain_id BIGINT NOT NULL CHECK (chain_id = 44005),
    tx_hash TEXT NOT NULL,
    block_hash TEXT NOT NULL,
    evidence_json TEXT NOT NULL,
    evidence_sha256 TEXT NOT NULL,
    requires_review BOOLEAN NOT NULL,
    UNIQUE(chain_id, tx_hash)
);
CREATE FUNCTION aevum_journal_reject_mutation() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
    RAISE EXCEPTION 'Aevum journal history is immutable';
END $$;
CREATE TRIGGER aevum_journal_policy_immutable BEFORE UPDATE OR DELETE OR TRUNCATE ON aevum_journal_policy FOR EACH STATEMENT EXECUTE FUNCTION aevum_journal_reject_mutation();
CREATE TRIGGER aevum_journal_invoice_immutable BEFORE UPDATE OR DELETE OR TRUNCATE ON aevum_journal_invoice FOR EACH STATEMENT EXECUTE FUNCTION aevum_journal_reject_mutation();
CREATE TRIGGER aevum_journal_reservation_immutable BEFORE UPDATE OR DELETE OR TRUNCATE ON aevum_journal_reservation FOR EACH STATEMENT EXECUTE FUNCTION aevum_journal_reject_mutation();
CREATE TRIGGER aevum_journal_observation_immutable BEFORE UPDATE OR DELETE OR TRUNCATE ON aevum_journal_observation FOR EACH STATEMENT EXECUTE FUNCTION aevum_journal_reject_mutation();
CREATE TRIGGER aevum_journal_migration_immutable BEFORE UPDATE OR DELETE OR TRUNCATE ON aevum_journal_migration FOR EACH STATEMENT EXECUTE FUNCTION aevum_journal_reject_mutation();
CREATE FUNCTION aevum_journal_head_guard() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
    IF NEW.singleton <> OLD.singleton OR NEW.epoch <> OLD.epoch + 1 OR
       NOT EXISTS (SELECT 1 FROM aevum_journal_policy WHERE epoch = NEW.epoch) OR
       (OLD.epoch > 0 AND (SELECT min_confirmations FROM aevum_journal_policy WHERE epoch = NEW.epoch) <
                          (SELECT min_confirmations FROM aevum_journal_policy WHERE epoch = OLD.epoch)) THEN
        RAISE EXCEPTION 'Invalid Aevum journal policy transition';
    END IF;
    RETURN NEW;
END $$;
CREATE TRIGGER aevum_journal_head_update BEFORE UPDATE ON aevum_journal_head FOR EACH ROW EXECUTE FUNCTION aevum_journal_head_guard();
CREATE TRIGGER aevum_journal_head_immutable BEFORE DELETE OR TRUNCATE ON aevum_journal_head FOR EACH STATEMENT EXECUTE FUNCTION aevum_journal_reject_mutation();
