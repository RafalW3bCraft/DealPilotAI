-- Preserve every existing reservation and receipt. Apply only after 019.
-- Find the original state constraint by its columns, not a server-generated name.
DO $migration$
DECLARE previous_state name;
BEGIN
    SELECT c.conname INTO STRICT previous_state
    FROM pg_constraint c
    WHERE c.conrelid = 'terminal3_dispatch'::regclass AND c.contype = 'c'
      AND (SELECT array_agg(a.attname::text ORDER BY a.attname)
           FROM pg_attribute a
           WHERE a.attrelid = c.conrelid AND a.attnum = ANY(c.conkey))
          = ARRAY['allowed', 'charged', 'evidence_digest', 'recorded_at'];
    EXECUTE 'ALTER TABLE terminal3_dispatch DROP CONSTRAINT ' || quote_ident(previous_state);
END;
$migration$;

ALTER TABLE terminal3_dispatch
    ADD COLUMN expired_unsent BOOLEAN NOT NULL DEFAULT FALSE,
    ADD CONSTRAINT terminal3_dispatch_outcome CHECK (
        (NOT expired_unsent AND (
            (charged IS NULL AND recorded_at IS NULL AND evidence_digest IS NULL AND allowed IS NULL)
            OR (charged IS NOT NULL AND recorded_at IS NOT NULL AND evidence_digest IS NOT NULL)
        ))
        OR (expired_unsent AND charged IS NOT NULL AND charged = 0
            AND recorded_at IS NOT NULL AND recorded_at >= expires_at
            AND evidence_digest IS NULL AND allowed IS NULL)
    );
