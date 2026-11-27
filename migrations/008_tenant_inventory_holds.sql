-- Explicit unpaid holds only. No payment or fulfillment state is created.
CREATE TABLE IF NOT EXISTS tenant_goods_quotes (
    id VARCHAR(32) PRIMARY KEY,
    organization_id VARCHAR(64) NOT NULL REFERENCES merchant_identity_organizations(id),
    shopper_actor VARCHAR(64) NOT NULL,
    request_key VARCHAR(128) NOT NULL,
    input_hash VARCHAR(64) NOT NULL,
    snapshot JSON NOT NULL,
    created_at BIGINT NOT NULL,
    expires_at BIGINT NOT NULL,
    state VARCHAR(16) NOT NULL CHECK (state IN ('QUOTED','CANCELED')),
    UNIQUE (shopper_actor, request_key),
    UNIQUE (id, organization_id, shopper_actor),
    CHECK (expires_at > created_at)
);
CREATE TABLE IF NOT EXISTS tenant_inventory_holds (
    quote_id VARCHAR(32) PRIMARY KEY,
    organization_id VARCHAR(64) NOT NULL,
    shopper_actor VARCHAR(64) NOT NULL,
    sku VARCHAR(64) NOT NULL,
    quantity BIGINT NOT NULL CHECK (quantity BETWEEN 1 AND 10),
    expires_at BIGINT NOT NULL,
    state VARCHAR(16) NOT NULL CHECK (state IN ('HELD','CANCELED','EXPIRED')),
    FOREIGN KEY (quote_id, organization_id, shopper_actor) REFERENCES tenant_goods_quotes(id, organization_id, shopper_actor),
    FOREIGN KEY (organization_id, sku) REFERENCES tenant_products(organization_id, sku)
);
CREATE INDEX IF NOT EXISTS ix_tenant_hold_availability ON tenant_inventory_holds(organization_id, sku, state, expires_at);
CREATE UNIQUE INDEX IF NOT EXISTS uq_active_tenant_hold ON tenant_inventory_holds(shopper_actor, organization_id, sku) WHERE state = 'HELD';
INSERT INTO commerce_schema_versions(version) VALUES (8) ON CONFLICT DO NOTHING;
