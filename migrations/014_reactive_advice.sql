-- Optional Reactive advice schema v1, separate from platform schema 9.
-- Additive only. Apply explicitly with commerce.reactive_advice.migrate_advice.
CREATE TABLE reactive_advice_schema (
  version INTEGER PRIMARY KEY CHECK (version = 1), checksum VARCHAR(64) NOT NULL
);
CREATE TABLE reactive_advice_runs (
  id VARCHAR(32) PRIMARY KEY,
  origin_key VARCHAR(64) NOT NULL UNIQUE,
  organization_id VARCHAR(64) NOT NULL REFERENCES merchant_identity_organizations(id),
  actor_id VARCHAR(64) NOT NULL,
  binding_sha256 VARCHAR(64) NOT NULL,
  evidence_json TEXT NOT NULL,
  evidence_sha256 VARCHAR(64) NOT NULL,
  grant_json TEXT NOT NULL,
  model_transport VARCHAR(16) NOT NULL,
  state VARCHAR(16) NOT NULL,
  result_json TEXT,
  result_sha256 VARCHAR(64),
  created_at BIGINT NOT NULL,
  updated_at BIGINT NOT NULL,
  CONSTRAINT reactive_advice_state CHECK (state IN ('CLAIMED','COMPLETED','UNAVAILABLE','REVIEW')),
  CONSTRAINT reactive_advice_transport CHECK (model_transport IN ('injected','provider-api')),
  CONSTRAINT reactive_advice_result CHECK (
    (state = 'COMPLETED' AND result_json IS NOT NULL AND result_sha256 IS NOT NULL) OR
    (state <> 'COMPLETED' AND result_json IS NULL AND result_sha256 IS NULL)),
  CONSTRAINT reactive_advice_time CHECK (updated_at >= created_at)
);
CREATE TABLE reactive_advice_usage (
  organization_id VARCHAR(64) NOT NULL REFERENCES merchant_identity_organizations(id),
  utc_day BIGINT NOT NULL,
  attempts BIGINT NOT NULL,
  PRIMARY KEY (organization_id, utc_day),
  CONSTRAINT reactive_advice_usage_bounds CHECK (utc_day >= 0 AND attempts BETWEEN 0 AND 100)
);
CREATE FUNCTION reactive_advice_runs_guard() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
  IF TG_OP IN ('DELETE','TRUNCATE') THEN RAISE EXCEPTION 'Reactive claims cannot be deleted'; END IF;
  IF (NEW.id,NEW.origin_key,NEW.organization_id,NEW.actor_id,NEW.binding_sha256,
      NEW.evidence_json,NEW.evidence_sha256,NEW.grant_json,NEW.model_transport,NEW.created_at)
    IS DISTINCT FROM
     (OLD.id,OLD.origin_key,OLD.organization_id,OLD.actor_id,OLD.binding_sha256,
      OLD.evidence_json,OLD.evidence_sha256,OLD.grant_json,OLD.model_transport,OLD.created_at)
    OR (OLD.state <> 'CLAIMED' AND NEW IS DISTINCT FROM OLD)
    OR (NEW.state = 'CLAIMED' AND NEW IS DISTINCT FROM OLD)
  THEN RAISE EXCEPTION 'Reactive claim identity and terminal history are immutable'; END IF;
  RETURN NEW;
END;
$$;
CREATE FUNCTION reactive_advice_usage_guard() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
  IF TG_OP IN ('DELETE','TRUNCATE') THEN RAISE EXCEPTION 'Reactive quota history cannot be deleted'; END IF;
  IF (NEW.organization_id,NEW.utc_day) IS DISTINCT FROM (OLD.organization_id,OLD.utc_day)
    OR NEW.attempts < OLD.attempts OR NEW.attempts > OLD.attempts + 1
  THEN RAISE EXCEPTION 'Reactive quota must advance monotonically'; END IF;
  RETURN NEW;
END;
$$;
CREATE FUNCTION reactive_advice_schema_guard() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
  RAISE EXCEPTION 'Reactive schema history is immutable';
END;
$$;
CREATE TRIGGER reactive_advice_runs_immutable BEFORE UPDATE OR DELETE ON reactive_advice_runs
FOR EACH ROW EXECUTE FUNCTION reactive_advice_runs_guard();
CREATE TRIGGER reactive_advice_runs_no_truncate BEFORE TRUNCATE ON reactive_advice_runs
FOR EACH STATEMENT EXECUTE FUNCTION reactive_advice_runs_guard();
CREATE TRIGGER reactive_advice_usage_monotonic BEFORE UPDATE OR DELETE ON reactive_advice_usage
FOR EACH ROW EXECUTE FUNCTION reactive_advice_usage_guard();
CREATE TRIGGER reactive_advice_usage_no_truncate BEFORE TRUNCATE ON reactive_advice_usage
FOR EACH STATEMENT EXECUTE FUNCTION reactive_advice_usage_guard();
CREATE TRIGGER reactive_advice_schema_immutable BEFORE UPDATE OR DELETE ON reactive_advice_schema
FOR EACH ROW EXECUTE FUNCTION reactive_advice_schema_guard();
CREATE TRIGGER reactive_advice_schema_no_truncate BEFORE TRUNCATE ON reactive_advice_schema
FOR EACH STATEMENT EXECUTE FUNCTION reactive_advice_schema_guard();
