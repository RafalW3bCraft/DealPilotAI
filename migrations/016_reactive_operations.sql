-- Optional additive operations v1; requires the explicitly applied 014 advice schema.
-- PostgreSQL row locking needs UPDATE on at least one column. These inert
-- markers permit locking without granting writes to membership, approval,
-- inventory, content or version authority. Runtime never updates the markers.
ALTER TABLE platform_memberships ADD COLUMN reactive_lock_marker BIGINT NOT NULL DEFAULT 0;
ALTER TABLE merchant_storefronts ADD COLUMN reactive_lock_marker BIGINT NOT NULL DEFAULT 0;
ALTER TABLE tenant_products ADD COLUMN reactive_lock_marker BIGINT NOT NULL DEFAULT 0;
CREATE TABLE reactive_operating_schema (
 version INTEGER PRIMARY KEY CHECK(version=1), checksum VARCHAR(64) NOT NULL
);
CREATE TABLE reactive_operating_deployments (
 id VARCHAR(32) PRIMARY KEY,
 organization_id VARCHAR(64) NOT NULL REFERENCES merchant_identity_organizations(id),
 actor_id VARCHAR(64) NOT NULL, policy_json TEXT NOT NULL, policy_digest VARCHAR(64) NOT NULL,
 created_at BIGINT NOT NULL CHECK(created_at>=0)
);
CREATE TABLE reactive_operating_grants (
 id VARCHAR(32) PRIMARY KEY,
 deployment_id VARCHAR(32) NOT NULL REFERENCES reactive_operating_deployments(id),
 organization_id VARCHAR(64) NOT NULL REFERENCES merchant_identity_organizations(id),
 actor_id VARCHAR(64) NOT NULL, epoch BIGINT NOT NULL CHECK(epoch>0),
 grant_json TEXT NOT NULL, grant_digest VARCHAR(64) NOT NULL,
 expires_at BIGINT NOT NULL, created_at BIGINT NOT NULL, revoked_at BIGINT, revoked_by VARCHAR(64),
 UNIQUE(organization_id,epoch), CHECK(expires_at>created_at),
 CHECK((revoked_at IS NULL AND revoked_by IS NULL) OR (revoked_at>=created_at AND revoked_by IS NOT NULL))
);
CREATE TABLE reactive_operating_cursors (
 deployment_id VARCHAR(32) NOT NULL REFERENCES reactive_operating_deployments(id),
 chain_id BIGINT NOT NULL CHECK(chain_id>0), next_block BIGINT NOT NULL CHECK(next_block>=0),
 PRIMARY KEY(deployment_id,chain_id)
);
CREATE TABLE reactive_operating_queue (
 id VARCHAR(32) PRIMARY KEY,
 deployment_id VARCHAR(32) NOT NULL REFERENCES reactive_operating_deployments(id),
 organization_id VARCHAR(64) NOT NULL REFERENCES merchant_identity_organizations(id),
 event_key VARCHAR(64) NOT NULL UNIQUE,
 event_json TEXT NOT NULL, event_digest VARCHAR(64) NOT NULL,
 state VARCHAR(16) NOT NULL CHECK(state='DISCOVERED' OR state='LEASED' OR state='DISPATCHED'),
 lease_token VARCHAR(32), lease_until BIGINT, worker VARCHAR(64),
 advice_run_id VARCHAR(32) REFERENCES reactive_advice_runs(id), created_at BIGINT NOT NULL,
 CHECK((state='DISCOVERED' AND lease_token IS NULL AND lease_until IS NULL AND worker IS NULL AND advice_run_id IS NULL)
 OR (state='LEASED' AND lease_token IS NOT NULL AND lease_until IS NOT NULL AND worker IS NOT NULL AND advice_run_id IS NULL)
 OR (state='DISPATCHED' AND lease_token IS NOT NULL AND lease_until IS NOT NULL AND worker IS NOT NULL AND advice_run_id IS NOT NULL))
);
CREATE TABLE reactive_operating_observations (
 id VARCHAR(32) PRIMARY KEY, queue_id VARCHAR(32) NOT NULL REFERENCES reactive_operating_queue(id),
 actor_id VARCHAR(64) NOT NULL, kind VARCHAR(32) NOT NULL,
 detail_json TEXT NOT NULL, detail_digest VARCHAR(64) NOT NULL, created_at BIGINT NOT NULL
);
CREATE TABLE reactive_operating_reconciliations (
 id VARCHAR(32) PRIMARY KEY, queue_id VARCHAR(32) NOT NULL REFERENCES reactive_operating_queue(id),
 actor_id VARCHAR(64) NOT NULL, kind VARCHAR(32) NOT NULL,
 detail_json TEXT NOT NULL, detail_digest VARCHAR(64) NOT NULL, created_at BIGINT NOT NULL
);
CREATE FUNCTION reactive_operating_immutable() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
 RAISE EXCEPTION 'Reactive operating history is immutable';
END;
$$;
CREATE FUNCTION reactive_operating_grant_guard() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
 IF TG_OP IN ('DELETE','TRUNCATE') THEN RAISE EXCEPTION 'Reactive grants are retained'; END IF;
 IF (NEW.id,NEW.deployment_id,NEW.organization_id,NEW.actor_id,NEW.epoch,NEW.grant_json,NEW.grant_digest,NEW.expires_at,NEW.created_at)
 IS DISTINCT FROM (OLD.id,OLD.deployment_id,OLD.organization_id,OLD.actor_id,OLD.epoch,OLD.grant_json,OLD.grant_digest,OLD.expires_at,OLD.created_at)
 OR (OLD.revoked_at IS NOT NULL AND (NEW.revoked_at,NEW.revoked_by) IS DISTINCT FROM (OLD.revoked_at,OLD.revoked_by))
 OR (NEW.revoked_at IS NULL AND OLD.revoked_at IS NOT NULL)
 THEN RAISE EXCEPTION 'Reactive grant epoch is immutable'; END IF;
 RETURN NEW;
END;
$$;
CREATE FUNCTION reactive_operating_cursor_guard() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
 IF TG_OP IN ('DELETE','TRUNCATE') THEN RAISE EXCEPTION 'Reactive cursors are retained'; END IF;
 IF (NEW.deployment_id,NEW.chain_id) IS DISTINCT FROM (OLD.deployment_id,OLD.chain_id) OR NEW.next_block<OLD.next_block
 THEN RAISE EXCEPTION 'Reactive cursors advance monotonically'; END IF;
 RETURN NEW;
END;
$$;
CREATE FUNCTION reactive_operating_queue_guard() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
 IF TG_OP IN ('DELETE','TRUNCATE') THEN RAISE EXCEPTION 'Reactive queue is retained'; END IF;
 IF (NEW.id,NEW.deployment_id,NEW.organization_id,NEW.event_key,NEW.event_json,NEW.event_digest,NEW.created_at)
 IS DISTINCT FROM (OLD.id,OLD.deployment_id,OLD.organization_id,OLD.event_key,OLD.event_json,OLD.event_digest,OLD.created_at)
 OR (OLD.state='DISPATCHED' AND NEW IS DISTINCT FROM OLD)
 OR (OLD.state='LEASED' AND NEW.state='DISCOVERED')
 OR (OLD.state='DISCOVERED' AND NEW.state<>'LEASED')
 THEN RAISE EXCEPTION 'Reactive dispatch cannot be reset or rewritten'; END IF;
 RETURN NEW;
END;
$$;
CREATE TRIGGER reactive_operating_deployments_guard BEFORE UPDATE OR DELETE ON reactive_operating_deployments FOR EACH ROW EXECUTE FUNCTION reactive_operating_immutable();
CREATE TRIGGER reactive_operating_deployments_truncate BEFORE TRUNCATE ON reactive_operating_deployments FOR EACH STATEMENT EXECUTE FUNCTION reactive_operating_immutable();
CREATE TRIGGER reactive_operating_schema_guard BEFORE UPDATE OR DELETE ON reactive_operating_schema FOR EACH ROW EXECUTE FUNCTION reactive_operating_immutable();
CREATE TRIGGER reactive_operating_schema_truncate BEFORE TRUNCATE ON reactive_operating_schema FOR EACH STATEMENT EXECUTE FUNCTION reactive_operating_immutable();
CREATE TRIGGER reactive_operating_grants_guard BEFORE UPDATE OR DELETE ON reactive_operating_grants FOR EACH ROW EXECUTE FUNCTION reactive_operating_grant_guard();
CREATE TRIGGER reactive_operating_grants_truncate BEFORE TRUNCATE ON reactive_operating_grants FOR EACH STATEMENT EXECUTE FUNCTION reactive_operating_grant_guard();
CREATE TRIGGER reactive_operating_cursors_guard BEFORE UPDATE OR DELETE ON reactive_operating_cursors FOR EACH ROW EXECUTE FUNCTION reactive_operating_cursor_guard();
CREATE TRIGGER reactive_operating_cursors_truncate BEFORE TRUNCATE ON reactive_operating_cursors FOR EACH STATEMENT EXECUTE FUNCTION reactive_operating_cursor_guard();
CREATE TRIGGER reactive_operating_queue_guard BEFORE UPDATE OR DELETE ON reactive_operating_queue FOR EACH ROW EXECUTE FUNCTION reactive_operating_queue_guard();
CREATE TRIGGER reactive_operating_queue_truncate BEFORE TRUNCATE ON reactive_operating_queue FOR EACH STATEMENT EXECUTE FUNCTION reactive_operating_queue_guard();
CREATE TRIGGER reactive_operating_observations_guard BEFORE UPDATE OR DELETE ON reactive_operating_observations FOR EACH ROW EXECUTE FUNCTION reactive_operating_immutable();
CREATE TRIGGER reactive_operating_observations_truncate BEFORE TRUNCATE ON reactive_operating_observations FOR EACH STATEMENT EXECUTE FUNCTION reactive_operating_immutable();
CREATE TRIGGER reactive_operating_reconciliations_guard BEFORE UPDATE OR DELETE ON reactive_operating_reconciliations FOR EACH ROW EXECUTE FUNCTION reactive_operating_immutable();
CREATE TRIGGER reactive_operating_reconciliations_truncate BEFORE TRUNCATE ON reactive_operating_reconciliations FOR EACH STATEMENT EXECUTE FUNCTION reactive_operating_immutable();
