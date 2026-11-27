CREATE TABLE IF NOT EXISTS merchant_identity_links (
    legacy_user_id VARCHAR(64) PRIMARY KEY REFERENCES merchant_identity_users(id),
    actor_id VARCHAR(64) NOT NULL UNIQUE
);
INSERT INTO commerce_schema_versions(version) VALUES (6) ON CONFLICT DO NOTHING;
