-- Explicit forward-only qualification migration. Keep 014/016 unchanged.
-- Reject rather than silently repair any existing half-populated revocation.
ALTER TABLE reactive_operating_grants DROP CONSTRAINT reactive_operating_grants_check1;
ALTER TABLE reactive_operating_grants ADD CONSTRAINT reactive_operating_grants_check1
 CHECK((revoked_at IS NULL AND revoked_by IS NULL) OR
       (revoked_at IS NOT NULL AND revoked_at>=created_at AND revoked_by IS NOT NULL));
CREATE TABLE reactive_foreground_schema (
 version INTEGER PRIMARY KEY CHECK(version=1), checksum VARCHAR(64) NOT NULL
);
CREATE TABLE reactive_foreground_fences (
 organization_id VARCHAR(64) PRIMARY KEY REFERENCES merchant_identity_organizations(id),
 token VARCHAR(32) NOT NULL, epoch BIGINT NOT NULL CHECK(epoch>0),
 grant_id VARCHAR(32) NOT NULL REFERENCES reactive_operating_grants(id),
 backend_pid INTEGER NOT NULL CHECK(backend_pid>0), advisory_key BIGINT NOT NULL,
 created_at BIGINT NOT NULL CHECK(created_at>=0), expires_at BIGINT NOT NULL CHECK(expires_at>created_at),
 active BOOLEAN NOT NULL
);
CREATE TABLE reactive_foreground_progress (
 queue_id VARCHAR(32) NOT NULL REFERENCES reactive_operating_queue(id),
 revision BIGINT NOT NULL CHECK(revision>0),
 organization_id VARCHAR(64) NOT NULL REFERENCES merchant_identity_organizations(id),
 deployment_id VARCHAR(32) NOT NULL REFERENCES reactive_operating_deployments(id),
 grant_id VARCHAR(32) NOT NULL REFERENCES reactive_operating_grants(id),
 policy_digest VARCHAR(64) NOT NULL, fence_epoch BIGINT NOT NULL CHECK(fence_epoch>0),
 lease_token VARCHAR(32) NOT NULL, progress_json TEXT NOT NULL, progress_digest VARCHAR(64) NOT NULL,
 created_at BIGINT NOT NULL CHECK(created_at>=0), PRIMARY KEY(queue_id,revision)
);
CREATE FUNCTION reactive_foreground_immutable() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
 RAISE EXCEPTION 'Reactive foreground history is immutable';
END;
$$;
CREATE FUNCTION reactive_foreground_fence_guard() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
 IF TG_OP IN ('DELETE','TRUNCATE') THEN RAISE EXCEPTION 'Reactive worker fence is retained'; END IF;
 IF (NEW.organization_id,NEW.advisory_key) IS DISTINCT FROM (OLD.organization_id,OLD.advisory_key)
 THEN RAISE EXCEPTION 'Reactive worker scope is immutable'; END IF;
 IF NEW.epoch=OLD.epoch THEN
  IF (NEW.token,NEW.grant_id,NEW.backend_pid,NEW.created_at,NEW.expires_at)
   IS DISTINCT FROM (OLD.token,OLD.grant_id,OLD.backend_pid,OLD.created_at,OLD.expires_at)
   OR (NOT OLD.active AND NEW.active)
  THEN RAISE EXCEPTION 'Reactive worker epoch cannot be renewed or reopened'; END IF;
 ELSIF NEW.epoch<>OLD.epoch+1 OR NOT NEW.active OR NEW.token=OLD.token OR NEW.created_at<OLD.created_at THEN
  RAISE EXCEPTION 'Reactive worker epoch must advance exactly once';
 END IF;
 RETURN NEW;
END;
$$;
CREATE TRIGGER reactive_foreground_schema_guard BEFORE UPDATE OR DELETE ON reactive_foreground_schema FOR EACH ROW EXECUTE FUNCTION reactive_foreground_immutable();
CREATE TRIGGER reactive_foreground_schema_truncate BEFORE TRUNCATE ON reactive_foreground_schema FOR EACH STATEMENT EXECUTE FUNCTION reactive_foreground_immutable();
CREATE TRIGGER reactive_foreground_progress_guard BEFORE UPDATE OR DELETE ON reactive_foreground_progress FOR EACH ROW EXECUTE FUNCTION reactive_foreground_immutable();
CREATE TRIGGER reactive_foreground_progress_truncate BEFORE TRUNCATE ON reactive_foreground_progress FOR EACH STATEMENT EXECUTE FUNCTION reactive_foreground_immutable();
CREATE TRIGGER reactive_foreground_fences_guard BEFORE UPDATE OR DELETE ON reactive_foreground_fences FOR EACH ROW EXECUTE FUNCTION reactive_foreground_fence_guard();
CREATE TRIGGER reactive_foreground_fences_truncate BEFORE TRUNCATE ON reactive_foreground_fences FOR EACH STATEMENT EXECUTE FUNCTION reactive_foreground_fence_guard();
