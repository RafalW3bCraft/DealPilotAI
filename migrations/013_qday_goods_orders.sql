-- Optional PostgreSQL-only goods rail v1; NOT an automatic platform migration.
-- Stop old workers before applying: old PayPal code is not rail-aware.
ALTER TABLE tenant_goods_orders ALTER COLUMN recipient TYPE VARCHAR(42);
ALTER TABLE tenant_goods_orders DROP CONSTRAINT tenant_goods_orders_provider_check;
ALTER TABLE tenant_goods_orders ADD CONSTRAINT tenant_goods_orders_provider_check
  CHECK (provider IN ('paypal_sandbox','qday_testnet'));
ALTER TABLE tenant_goods_orders ADD CONSTRAINT tenant_goods_orders_rail_check CHECK (
  (provider = 'paypal_sandbox' AND recipient ~ '^[A-Z0-9]{13}$') OR
  (provider = 'qday_testnet' AND recipient ~ '^0x[0-9a-f]{40}$'
    AND state IN ('PREPARED','CAPTURE_PENDING','REQUIRES_REVIEW','PAID','CANCELED')
    AND approval_url IS NULL)
);
CREATE TABLE qday_goods_schema (version INTEGER PRIMARY KEY CHECK(version=1), checksum VARCHAR(64) NOT NULL);
CREATE TABLE qday_goods_terms (
  order_id VARCHAR(32) PRIMARY KEY REFERENCES tenant_goods_orders(id),
  session_hash VARCHAR(64) NOT NULL,
  proof_id VARCHAR(32) NOT NULL REFERENCES aevum_wallet_challenges(id),
  policy_epoch BIGINT NOT NULL REFERENCES aevum_journal_policy(epoch),
  invoice_json TEXT NOT NULL,
  consent_digest VARCHAR(64) NOT NULL,
  consent_at BIGINT,
  tx_hash VARCHAR(66) UNIQUE,
  receipt_json TEXT,
  receipt_sha256 VARCHAR(64),
  review_required BOOLEAN NOT NULL DEFAULT FALSE,
  CHECK ((tx_hash IS NULL AND receipt_json IS NULL AND receipt_sha256 IS NULL) OR
         (tx_hash IS NOT NULL AND receipt_json IS NOT NULL AND receipt_sha256 IS NOT NULL)),
  CHECK (receipt_json IS NULL OR consent_at IS NOT NULL),
  CHECK (NOT review_required OR receipt_json IS NOT NULL)
);
CREATE FUNCTION qday_goods_terms_guard() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
  IF TG_OP = 'DELETE' THEN RAISE EXCEPTION 'QDay terms cannot be deleted'; END IF;
  IF (NEW.order_id, NEW.session_hash, NEW.proof_id, NEW.policy_epoch, NEW.invoice_json, NEW.consent_digest)
       IS DISTINCT FROM
     (OLD.order_id, OLD.session_hash, OLD.proof_id, OLD.policy_epoch, OLD.invoice_json, OLD.consent_digest)
     OR (OLD.consent_at IS NOT NULL AND NEW.consent_at IS DISTINCT FROM OLD.consent_at)
     OR (OLD.tx_hash IS NOT NULL AND (NEW.tx_hash,NEW.receipt_json,NEW.receipt_sha256)
           IS DISTINCT FROM (OLD.tx_hash,OLD.receipt_json,OLD.receipt_sha256))
     OR (OLD.review_required IS TRUE AND NEW.review_required IS DISTINCT FROM TRUE)
  THEN RAISE EXCEPTION 'QDay terms and retained evidence are immutable'; END IF;
  RETURN NEW;
END;
$$;
CREATE TRIGGER qday_goods_terms_immutable BEFORE UPDATE OR DELETE ON qday_goods_terms
FOR EACH ROW EXECUTE FUNCTION qday_goods_terms_guard();
