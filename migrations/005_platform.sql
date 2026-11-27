-- Additive platform schema snapshot. Never regenerate an applied migration.

CREATE TABLE IF NOT EXISTS merchant_identity_organizations (
	id VARCHAR(64) NOT NULL, 
	name VARCHAR(200) NOT NULL, 
	email_domain VARCHAR(253) NOT NULL, 
	PRIMARY KEY (id)
);

CREATE TABLE IF NOT EXISTS merchant_identity_users (
	id VARCHAR(64) NOT NULL, 
	email VARCHAR(254) NOT NULL, 
	password_hash VARCHAR(512) NOT NULL, 
	PRIMARY KEY (id), 
	UNIQUE (email)
);

CREATE TABLE IF NOT EXISTS merchant_identity_invitations (
	id VARCHAR(64) NOT NULL, 
	token_hash VARCHAR(64) NOT NULL, 
	organization_id VARCHAR(64) NOT NULL, 
	email VARCHAR(254) NOT NULL, 
	role VARCHAR(16) NOT NULL, 
	expires_at BIGINT NOT NULL, 
	consumed_at BIGINT, 
	PRIMARY KEY (id), 
	UNIQUE (token_hash), 
	FOREIGN KEY(organization_id) REFERENCES merchant_identity_organizations (id)
);

CREATE TABLE IF NOT EXISTS merchant_identity_memberships (
	user_id VARCHAR(64) NOT NULL, 
	organization_id VARCHAR(64) NOT NULL, 
	role VARCHAR(16) NOT NULL, 
	PRIMARY KEY (user_id, organization_id), 
	FOREIGN KEY(user_id) REFERENCES merchant_identity_users (id), 
	FOREIGN KEY(organization_id) REFERENCES merchant_identity_organizations (id)
);

CREATE TABLE IF NOT EXISTS merchant_identity_invitation_issuers (
	invitation_id VARCHAR(64) NOT NULL, 
	user_id VARCHAR(64) NOT NULL, 
	PRIMARY KEY (invitation_id), 
	FOREIGN KEY(invitation_id) REFERENCES merchant_identity_invitations (id), 
	FOREIGN KEY(user_id) REFERENCES merchant_identity_users (id)
);

CREATE TABLE IF NOT EXISTS merchant_identity_sessions (
	token_hash VARCHAR(64) NOT NULL, 
	user_id VARCHAR(64) NOT NULL, 
	organization_id VARCHAR(64) NOT NULL, 
	expires_at BIGINT NOT NULL, 
	PRIMARY KEY (token_hash), 
	FOREIGN KEY(user_id, organization_id) REFERENCES merchant_identity_memberships (user_id, organization_id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS shopper_identities (
	actor_id VARCHAR(32) NOT NULL, 
	provider VARCHAR(16) NOT NULL, 
	issuer VARCHAR(63) NOT NULL, 
	subject VARCHAR(128) NOT NULL, 
	PRIMARY KEY (actor_id), 
	CONSTRAINT uq_shopper_provider_subject UNIQUE (provider, issuer, subject)
);

CREATE TABLE IF NOT EXISTS tenant_products (
	organization_id VARCHAR(64) NOT NULL, 
	sku VARCHAR(64) NOT NULL, 
	content JSON NOT NULL, 
	stock BIGINT NOT NULL, 
	version BIGINT NOT NULL, 
	PRIMARY KEY (organization_id, sku)
);

CREATE TABLE IF NOT EXISTS tenant_stock_events (
	id VARCHAR(64) NOT NULL, 
	organization_id VARCHAR(64) NOT NULL, 
	sku VARCHAR(64) NOT NULL, 
	actor_user_id VARCHAR(64) NOT NULL, 
	kind VARCHAR(16) NOT NULL, 
	delta BIGINT NOT NULL, 
	stock_before BIGINT NOT NULL, 
	stock_after BIGINT NOT NULL, 
	product_version BIGINT NOT NULL, 
	reason VARCHAR(500) NOT NULL, 
	created_at BIGINT NOT NULL, 
	PRIMARY KEY (id)
);

CREATE INDEX IF NOT EXISTS ix_tenant_stock_events_organization_id ON tenant_stock_events (organization_id);

CREATE TABLE IF NOT EXISTS merchant_storefronts (
	organization_id VARCHAR(64) NOT NULL, 
	slug VARCHAR(64) NOT NULL, 
	status VARCHAR(16) NOT NULL, 
	version BIGINT NOT NULL, 
	PRIMARY KEY (organization_id), 
	CHECK (status IN ('pending','approved','rejected','suspended')), 
	FOREIGN KEY(organization_id) REFERENCES merchant_identity_organizations (id), 
	UNIQUE (slug)
);

CREATE TABLE IF NOT EXISTS platform_audit_events (
	id VARCHAR(32) NOT NULL, 
	actor_id VARCHAR(64) NOT NULL, 
	organization_id VARCHAR(64), 
	operation VARCHAR(48) NOT NULL, 
	reason VARCHAR(500) NOT NULL, 
	created_at BIGINT NOT NULL, 
	PRIMARY KEY (id)
);

CREATE TABLE IF NOT EXISTS platform_memberships (
	actor_id VARCHAR(64) NOT NULL, 
	organization_id VARCHAR(64) NOT NULL, 
	role VARCHAR(16) NOT NULL, 
	PRIMARY KEY (actor_id, organization_id), 
	CHECK (role IN ('owner','operator','viewer')), 
	FOREIGN KEY(organization_id) REFERENCES merchant_identity_organizations (id)
);

CREATE TABLE IF NOT EXISTS platform_roles (
	slot VARCHAR(32) NOT NULL, 
	actor_id VARCHAR(64) NOT NULL, 
	PRIMARY KEY (slot), 
	UNIQUE (actor_id)
);

CREATE TABLE IF NOT EXISTS service_requests (
	id VARCHAR(32) NOT NULL, 
	shopper_actor VARCHAR(64) NOT NULL, 
	organization_id VARCHAR(64) NOT NULL, 
	request_key VARCHAR(128) NOT NULL, 
	input_hash VARCHAR(64) NOT NULL, 
	snapshot JSON NOT NULL, 
	state VARCHAR(24) NOT NULL, 
	payment_status VARCHAR(16) NOT NULL, 
	version BIGINT NOT NULL, 
	PRIMARY KEY (id), 
	UNIQUE (shopper_actor, request_key), 
	CHECK (state IN ('requested','accepted','in_progress','delivered','completed','rejected','canceled')), 
	CHECK (payment_status = 'UNPAID')
);

CREATE INDEX IF NOT EXISTS ix_service_requests_organization_id ON service_requests (organization_id);

CREATE TABLE IF NOT EXISTS community_reports (
	id VARCHAR(32) NOT NULL, 
	reporter VARCHAR(64) NOT NULL, 
	target_type VARCHAR(16) NOT NULL, 
	target_id VARCHAR(32) NOT NULL, 
	PRIMARY KEY (id), 
	UNIQUE (reporter, target_type, target_id)
);

CREATE TABLE IF NOT EXISTS community_threads (
	id VARCHAR(32) NOT NULL, 
	board VARCHAR(32) NOT NULL, 
	author VARCHAR(64) NOT NULL, 
	title VARCHAR(160) NOT NULL, 
	text TEXT NOT NULL, 
	created_at BIGINT NOT NULL, 
	hidden BOOLEAN NOT NULL, 
	deleted BOOLEAN NOT NULL, 
	PRIMARY KEY (id)
);

CREATE INDEX IF NOT EXISTS ix_community_threads_board ON community_threads (board);

CREATE TABLE IF NOT EXISTS community_replies (
	id VARCHAR(32) NOT NULL, 
	thread_id VARCHAR(32) NOT NULL, 
	author VARCHAR(64) NOT NULL, 
	text TEXT NOT NULL, 
	created_at BIGINT NOT NULL, 
	hidden BOOLEAN NOT NULL, 
	deleted BOOLEAN NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(thread_id) REFERENCES community_threads (id)
);

CREATE INDEX IF NOT EXISTS ix_community_replies_thread_id ON community_replies (thread_id);

CREATE TABLE IF NOT EXISTS support_conversations (
	id VARCHAR(32) NOT NULL, 
	shopper_actor VARCHAR(64) NOT NULL, 
	organization_id VARCHAR(64) NOT NULL, 
	request_key VARCHAR(128) NOT NULL, 
	product_sku VARCHAR(64), 
	state VARCHAR(16) NOT NULL, 
	PRIMARY KEY (id), 
	UNIQUE (shopper_actor, request_key)
);

CREATE INDEX IF NOT EXISTS ix_support_conversations_organization_id ON support_conversations (organization_id);

CREATE INDEX IF NOT EXISTS ix_support_conversations_shopper_actor ON support_conversations (shopper_actor);

CREATE TABLE IF NOT EXISTS support_messages (
	id SERIAL NOT NULL, 
	conversation_id VARCHAR(32) NOT NULL, 
	actor_id VARCHAR(64) NOT NULL, 
	client_key VARCHAR(128) NOT NULL, 
	text TEXT NOT NULL, 
	created_at BIGINT NOT NULL, 
	PRIMARY KEY (id), 
	UNIQUE (conversation_id, actor_id, client_key), 
	FOREIGN KEY(conversation_id) REFERENCES support_conversations (id)
);

CREATE INDEX IF NOT EXISTS ix_support_messages_conversation_id ON support_messages (conversation_id);

CREATE TABLE IF NOT EXISTS support_read_positions (
	conversation_id VARCHAR(32) NOT NULL, 
	actor_id VARCHAR(64) NOT NULL, 
	message_id BIGINT NOT NULL, 
	PRIMARY KEY (conversation_id, actor_id), 
	FOREIGN KEY(conversation_id) REFERENCES support_conversations (id)
);

CREATE TABLE IF NOT EXISTS support_message_reports (
	id VARCHAR(32) NOT NULL, 
	message_id INTEGER NOT NULL, 
	reporter VARCHAR(64) NOT NULL, 
	reason VARCHAR(500) NOT NULL, 
	PRIMARY KEY (id), 
	UNIQUE (message_id, reporter), 
	FOREIGN KEY(message_id) REFERENCES support_messages (id)
);

CREATE TABLE IF NOT EXISTS guest_order_claims (
	attempt_id INTEGER NOT NULL, 
	guest_actor VARCHAR(64) NOT NULL, 
	shopper_actor VARCHAR(64) NOT NULL, 
	created_at TIMESTAMP WITHOUT TIME ZONE DEFAULT now() NOT NULL, 
	PRIMARY KEY (attempt_id), 
	FOREIGN KEY(attempt_id) REFERENCES checkout_attempts (id)
);

INSERT INTO commerce_schema_versions(version) VALUES (5) ON CONFLICT DO NOTHING;
