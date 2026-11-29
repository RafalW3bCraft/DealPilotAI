-- Conversion closes the old unpaid hold atomically. Ambiguous payments retain
-- an independent order reservation, even after the quote's original expiration.
CREATE TABLE IF NOT EXISTS tenant_goods_orders (
    id VARCHAR(32) PRIMARY KEY,
    quote_id VARCHAR(32) NOT NULL UNIQUE,
    organization_id VARCHAR(64) NOT NULL,
    shopper_actor VARCHAR(64) NOT NULL,
    sku VARCHAR(64) NOT NULL,
    quantity BIGINT NOT NULL CHECK (quantity BETWEEN 1 AND 10),
    snapshot JSON NOT NULL,
    recipient VARCHAR(13) NOT NULL,
    provider VARCHAR(32) NOT NULL CHECK (provider = 'paypal_sandbox'),
    provider_order_id VARCHAR(64) UNIQUE,
    capture_id VARCHAR(64) UNIQUE,
    approval_url VARCHAR(2048),
    state VARCHAR(24) NOT NULL CHECK (state IN ('PREPARED','CREATE_PENDING','AWAITING_APPROVAL','CAPTURE_PENDING','REQUIRES_REVIEW','PAID','CANCELED')),
    fulfillment_state VARCHAR(24) NOT NULL CHECK (fulfillment_state IN ('UNFULFILLED','PROCESSING','READY','DELIVERED','COMPLETED')),
    version BIGINT NOT NULL CHECK (version > 0),
    created_at BIGINT NOT NULL,
    expires_at BIGINT NOT NULL CHECK (expires_at > created_at),
    FOREIGN KEY (quote_id, organization_id, shopper_actor) REFERENCES tenant_goods_quotes(id, organization_id, shopper_actor),
    FOREIGN KEY (organization_id, sku) REFERENCES tenant_products(organization_id, sku),
    CHECK (state = 'PAID' OR fulfillment_state = 'UNFULFILLED'),
    CHECK (state != 'PAID' OR (capture_id IS NOT NULL AND provider_order_id IS NOT NULL))
);
CREATE INDEX IF NOT EXISTS ix_tenant_order_stock ON tenant_goods_orders(organization_id, sku, state);
INSERT INTO commerce_schema_versions(version) VALUES (9) ON CONFLICT DO NOTHING;
