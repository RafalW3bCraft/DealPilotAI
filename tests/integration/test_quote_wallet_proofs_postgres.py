"""Canonical catalog/quote scope, real local signatures and actual PostgreSQL."""
from uuid import uuid4

import pytest

pytest.importorskip('eth_account', reason='Install requirements-qday.txt for wallet cryptography')

from commerce.quote_wallet_proofs import QuoteWalletProofs
from commerce.tenant_orders import TenantOrders
from integrations.aevum.errors import PaymentUnverified
from integrations.aevum.wallet_proofs import WalletProofs, migrate_wallet_proofs
from tests.commerce.test_merchant_catalog import product
from tests.commerce.test_tenant_orders import SandboxGateway
from tests.integration.test_aevum_wallet_proofs_postgres import ReadRPC, SESSION, signed
from tests.integration.test_tenant_reservations_postgres import postgres_inventory  # noqa: F401


@pytest.fixture
def binding(postgres_inventory, monkeypatch):
    from eth_account import Account
    directory, catalog, reservations = postgres_inventory
    now = [1700000000]
    monkeypatch.setattr('commerce.tenant_reservations.time', lambda: now[0])
    reservations.clock = lambda: now[0]
    migrate_wallet_proofs(directory.engine)
    proofs = WalletProofs(directory.engine, origin='https://ifdeal.tech', clock=lambda: now[0])
    bridge = QuoteWalletProofs(reservations, proofs)
    quote = reservations.quote('buyer', 'pg-store', 'SKU-1', 1, uuid4().hex)
    wallet = Account.create()
    return directory, catalog, reservations, bridge, quote, wallet, now


def held(binding):
    _, _, reservations, bridge, quote, wallet, _ = binding
    reservations.reserve('buyer', quote['id'])
    challenge = bridge.issue('buyer', SESSION, quote['id'], wallet.address)
    return challenge, signed(wallet, challenge['message'])


def test_buyer_wallet_proof_uses_server_catalog_terms_without_creating_payment(binding):
    directory, catalog, reservations, bridge, quote, wallet, _ = binding
    challenge, signature = held(binding)
    assert quote['total'] == '12.50' and quote['currency'] == 'USD'
    result = bridge.verify('buyer', SESSION, quote['id'], challenge['id'], signature, ReadRPC())
    assert result['wallet_address'] == wallet.address.lower()
    assert result['payment_authorized'] is False
    assert bridge.require('buyer', SESSION, quote['id'], challenge['id']) == result
    assert reservations.get('buyer', quote['id'])['payment_status'] == 'UNPAID'
    assert catalog.products('merchant')[0].stock == 1
    assert directory.published_products('pg-store')[0].stock == 0  # existing hold only


@pytest.mark.parametrize('actor', ['other-buyer', 'merchant', 'admin'])
def test_merchant_and_platform_roles_cannot_prove_control_for_a_buyer(binding, actor):
    _, _, _, bridge, quote, wallet, _ = binding
    held(binding)
    with pytest.raises(PermissionError):
        bridge.issue(actor, SESSION, quote['id'], wallet.address)


def test_unheld_quote_and_expired_wallet_proof_are_not_payment_authority(binding):
    _, _, _, bridge, quote, wallet, now = binding
    with pytest.raises(PaymentUnverified):
        bridge.issue('buyer', SESSION, quote['id'], wallet.address)
    challenge, signature = held(binding)
    bridge.verify('buyer', SESSION, quote['id'], challenge['id'], signature, ReadRPC())
    now[0] = challenge['expires_at']
    with pytest.raises(PaymentUnverified):
        bridge.require('buyer', SESSION, quote['id'], challenge['id'])


@pytest.mark.parametrize('change', ['cancel', 'expire', 'price', 'suspend', 'paypal-order'])
def test_changed_quote_store_or_order_blocks_existing_proof(binding, change):
    directory, catalog, reservations, bridge, quote, _, now = binding
    challenge, signature = held(binding)
    bridge.verify('buyer', SESSION, quote['id'], challenge['id'], signature, ReadRPC())
    org = quote['organization_id']
    if change == 'cancel':
        reservations.cancel('buyer', quote['id'])
    elif change == 'expire':
        now[0] = quote['expires_at']
    elif change == 'price':
        catalog.upsert('merchant', [product(price='19.00')])
    elif change == 'suspend':
        directory.decide('admin', org, 'suspended', 'Review required')
    else:
        orders = TenantOrders(reservations, gateway=SandboxGateway(), recipients={org: 'MERCHANT12345'})
        orders.prepare('buyer', quote['id'])
    with pytest.raises((ValueError, PaymentUnverified)):
        bridge.require('buyer', SESSION, quote['id'], challenge['id'])


def test_cancel_during_rpc_never_returns_usable_binding(binding):
    _, _, reservations, bridge, quote, _, _ = binding
    challenge, signature = held(binding)
    class CancelRPC(ReadRPC):
        def call(self, method, params):
            reservations.cancel('buyer', quote['id'])
            return super().call(method, params)
    with pytest.raises(PaymentUnverified):
        bridge.verify('buyer', SESSION, quote['id'], challenge['id'], signature, CancelRPC())
    with pytest.raises(PaymentUnverified):
        bridge.require('buyer', SESSION, quote['id'], challenge['id'])


def test_session_rotation_rejects_prior_binding(binding):
    _, _, _, bridge, quote, _, _ = binding
    challenge, signature = held(binding)
    bridge.verify('buyer', SESSION, quote['id'], challenge['id'], signature, ReadRPC())
    with pytest.raises(PaymentUnverified):
        bridge.require('buyer', 'ef' * 32, quote['id'], challenge['id'])
