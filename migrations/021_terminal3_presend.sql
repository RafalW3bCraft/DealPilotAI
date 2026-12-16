-- Forward-only after 020. Stop dispatchers and keep this journal on rollback.
-- NULL marks legacy rows: unresolved requests may already have been sent.
-- The short ALTER needs ACCESS EXCLUSIVE and validates existing rows.
SET LOCAL lock_timeout = '5s';
ALTER TABLE terminal3_dispatch
    ADD COLUMN send_phase TEXT,
    DROP CONSTRAINT terminal3_dispatch_outcome,
    ADD CONSTRAINT terminal3_dispatch_outcome CHECK (
        CASE
            WHEN expired_unsent THEN
                (send_phase IS NULL OR send_phase = 'expired')
                AND charged IS NOT NULL AND charged = 0
                AND recorded_at IS NOT NULL AND recorded_at >= expires_at
                AND evidence_digest IS NULL AND allowed IS NULL
            WHEN send_phase = 'blocked' THEN
                charged IS NOT NULL AND charged = 0
                AND recorded_at IS NOT NULL AND recorded_at < expires_at
                AND evidence_digest IS NULL AND allowed IS NULL
            WHEN send_phase = 'pending' THEN
                charged IS NULL AND recorded_at IS NULL AND evidence_digest IS NULL AND allowed IS NULL
            WHEN send_phase IS NULL OR send_phase = 'attempted' THEN
                (charged IS NULL AND recorded_at IS NULL AND evidence_digest IS NULL AND allowed IS NULL)
                OR (charged IS NOT NULL AND recorded_at IS NOT NULL AND evidence_digest IS NOT NULL)
            ELSE FALSE
        END
    );
