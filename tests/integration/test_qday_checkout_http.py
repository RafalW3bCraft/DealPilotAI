"""Actual local PG/Flask and signatures; identity/RPC are deterministic doubles."""
import hashlib

import pytest

pytest.importorskip('eth_account', reason='Install requirements-qday.txt for wallet cryptography')

from web.qday_checkout import register_qday_checkout
from tests.commerce.test_platform_routes import actor_client, platform, post  # noqa: F401
from tests.integration.test_qday_goods_orders_postgres import checkout, binding, postgres_inventory  # noqa: F401
from tests.integration.test_aevum_wallet_proofs_postgres import ReadRPC, signed


@pytest.fixture
def http_checkout(checkout, platform):
    app, _ = platform
    service, quote, _, original = checkout
    class Identities:
        def resolve_session(self, value):
            from commerce.firebase_shopper_session import ShopperAuthenticationError
            if value not in {'buyer', 'merchant', 'other'}:
                raise ShopperAuthenticationError('Invalid test identity')
            return value
    app.extensions['shopper_sessions'] = Identities()
    app.extensions['merchant_directory'] = service.directory
    app.extensions['tenant_reservations'] = service.reservations
    class ControlledRPC(ReadRPC):
        delegate = None
        def call(self, method, params):
            return self.delegate.call(method, params) if self.delegate else super().call(method, params)
    rpc = ControlledRPC()
    app.extensions['test_qday_rpc'] = rpc
    register_qday_checkout(app, service, rpc)
    return app, service, quote, original


def test_routes_require_fresh_identity_csrf_and_canonical_buyer(http_checkout):
    app, _, quote, _ = http_checkout
    path = '/api/qday/quotes/'+quote['id']+'/wallet'
    public = app.test_client()
    assert public.get('/qday/quotes/'+quote['id']).status_code == 302
    assert public.post(path, json={}).status_code == 403
    assert post(public, path, {'address': '0x'+'11'*20}).status_code == 401
    assert post(actor_client(app, 'other'), path, {'address': '0x'+'11'*20}).status_code == 403
    buyer = actor_client(app, 'buyer')
    page = buyer.get('/qday/quotes/'+quote['id'])
    assert page.status_code == 200 and page.headers['Cache-Control'] == 'no-store'
    assert b'QDay Testnet' in page.data and b'No private key' in page.data
    integration_page = buyer.get('/integrations')
    assert b'QDay Testnet invoice checkout' in integration_page.data
    assert b'No crypto transfers are enabled' not in integration_page.data


def test_http_wallet_binding_and_order_preparation_never_release_calldata(http_checkout):
    app, service, quote, original = http_checkout
    buyer = actor_client(app, 'buyer')
    endpoint = '/api/qday/quotes/'+quote['id']
    challenge = post(buyer, endpoint+'/wallet', {'address': original[-2].address})
    assert challenge.status_code == 201
    signature = signed(original[-2], challenge.json['message'])
    proof = post(buyer, endpoint+'/proof', {'proof_id': challenge.json['id'], 'signature': signature})
    assert proof.status_code == 200 and proof.json['payment_authorized'] is False
    order = post(buyer, endpoint+'/order', {'proof_id': challenge.json['id']})
    assert order.status_code == 201 and order.json['payment_status'] == 'PREPARED'
    assert 'approval' not in order.json and 'payment' not in order.json
    identifier = order.json['id']
    assert buyer.get('/qday/orders/'+identifier).status_code == 200
    assert actor_client(app, 'other').get('/api/qday/orders/'+identifier).status_code == 403
    assert post(buyer, '/api/qday/orders/'+identifier+'/authorize', {'consent': False,
        'consent_digest': order.json['consent_digest']}).status_code == 400
    assert service.get('buyer', identifier)['payment_status'] == 'PREPARED'
    plan = post(buyer, '/api/qday/orders/'+identifier+'/authorize', {'consent': True,
        'consent_digest': order.json['consent_digest']})
    assert plan.status_code == 200 and plan.json['broadcast'] is False
    assert service.get('buyer', identifier)['payment_status'] == 'CAPTURE_PENDING'
    listing = service.fulfillment_orders('merchant')
    assert listing[0]['id'] == identifier and listing[0]['buyer_view'] is False
    assert 'payer' not in listing[0] and 'consent_digest' not in listing[0]
    assert service.fulfillment_orders('other') == []
    assert actor_client(app, 'merchant').get('/qday/orders').status_code == 200
    assert post(actor_client(app, 'other'), '/api/qday/orders/'+identifier+'/fulfillment',
        {'state': 'PROCESSING', 'version': 1, 'reason': 'Unauthorized'}).status_code == 403
    with buyer.session_transaction() as state:
        actual = hashlib.sha256(state.token.encode('ascii')).hexdigest()
    with service.engine.connect() as conn:
        from sqlalchemy import text
        assert conn.execute(text('SELECT session_hash FROM qday_goods_terms WHERE order_id=:id'),
                            {'id': identifier}).scalar_one() == actual


@pytest.mark.parametrize('payload', [{}, {'actor': 'buyer', 'address': '0x'+'11'*20},
                                     {'address': '0x0'}, {'address': None}])
def test_wallet_request_rejects_extra_identity_fields_or_invalid_address(http_checkout, payload):
    app, _, quote, _ = http_checkout
    assert post(actor_client(app, 'buyer'), '/api/qday/quotes/'+quote['id']+'/wallet', payload).status_code == 400


def test_unregistered_feature_is_absent(platform):
    app, _ = platform
    assert app.test_client().get('/qday/orders/'+'ab'*16).status_code == 404


def test_server_session_rotation_invalidates_original_order_consent(http_checkout):
    app, service, quote, original = http_checkout
    buyer = actor_client(app, 'buyer')
    endpoint = '/api/qday/quotes/'+quote['id']
    challenge = post(buyer, endpoint+'/wallet', {'address': original[-2].address}).json
    post(buyer, endpoint+'/proof', {'proof_id': challenge['id'], 'signature': signed(original[-2], challenge['message'])})
    order = post(buyer, endpoint+'/order', {'proof_id': challenge['id']}).json
    with buyer.session_transaction() as state:
        app.session_interface.regenerate(state)
    result = post(buyer, '/api/qday/orders/'+order['id']+'/authorize',
                  {'consent': True, 'consent_digest': order['consent_digest']})
    assert result.status_code == 400
    assert service.get('buyer', order['id'])['payment_status'] == 'PREPARED'


def test_revoked_identity_cannot_use_a_previously_authenticated_session(http_checkout):
    app, _, quote, _ = http_checkout
    buyer = actor_client(app, 'buyer')
    class Revoked:
        def resolve_session(self, value):
            from commerce.firebase_shopper_session import ShopperAuthenticationError
            raise ShopperAuthenticationError('Revoked')
    app.extensions['shopper_sessions'] = Revoked()
    response = post(buyer, '/api/qday/quotes/'+quote['id']+'/wallet', {'address': '0x'+'11'*20})
    assert response.status_code == 401


def test_untrusted_actor_fields_and_payment_hashes_never_settle_an_order(http_checkout):
    app, service, quote, original = http_checkout
    buyer = actor_client(app, 'buyer')
    endpoint = '/api/qday/quotes/'+quote['id']
    challenge = post(buyer, endpoint+'/wallet', {'address': original[-2].address}).json
    post(buyer, endpoint+'/proof', {'proof_id': challenge['id'], 'signature': signed(original[-2], challenge['message'])})
    order = post(buyer, endpoint+'/order', {'proof_id': challenge['id']}).json
    base = '/api/qday/orders/'+order['id']
    post(buyer, base+'/authorize', {'consent': True, 'consent_digest': order['consent_digest']})
    response = post(buyer, base+'/reconcile', {'tx_hash': '0x'+'aa'*32})
    assert response.status_code == 409
    assert service.get('buyer', order['id'])['payment_status'] == 'CAPTURE_PENDING'
    assert post(buyer, base+'/reconcile', {'tx_hash': '0x'+'aa'*32, 'actor': 'buyer'}).status_code == 400


def test_rpc_quota_is_identity_scoped_even_after_cookie_rotation(http_checkout):
    app, _, quote, _ = http_checkout
    buyer = actor_client(app, 'buyer')
    for _ in range(10):
        assert post(buyer, '/api/qday/quotes/'+quote['id']+'/proof',
                    {'proof_id': 'ab'*16, 'signature': 'invalid'}).status_code in {400, 409}
    response = post(actor_client(app, 'buyer'), '/api/qday/quotes/'+quote['id']+'/proof',
                    {'proof_id': 'ab'*16, 'signature': 'invalid'})
    assert response.status_code == 429 and response.headers['Retry-After'] == '60'


def test_paid_order_fulfillment_and_review_flag_are_visible_but_cannot_be_bypassed(http_checkout):
    from tests.integration.test_qday_goods_orders_postgres import payment_rpc, TX
    app, service, quote, original = http_checkout
    buyer = actor_client(app, 'buyer')
    base = '/api/qday/quotes/'+quote['id']
    challenge = post(buyer, base+'/wallet', {'address': original[-2].address}).json
    post(buyer, base+'/proof', {'proof_id': challenge['id'], 'signature': signed(original[-2], challenge['message'])})
    order = post(buyer, base+'/order', {'proof_id': challenge['id']}).json
    base = '/api/qday/orders/'+order['id']
    plan = post(buyer, base+'/authorize', {'consent': True, 'consent_digest': order['consent_digest']}).json
    app.extensions['test_qday_rpc'].delegate = payment_rpc(order, plan)
    paid = post(buyer, base+'/reconcile', {'tx_hash': TX})
    assert paid.status_code == 200 and paid.json['payment_status'] == 'PAID'
    merchant = actor_client(app, 'merchant')
    version = service.fulfillment_orders('merchant')[0]['version']
    update = {'state': 'PROCESSING', 'version': version, 'reason': 'Actually preparing the test order'}
    assert post(buyer, base+'/fulfillment', update).status_code == 403
    assert post(merchant, base+'/fulfillment', update).status_code == 200
    assert post(merchant, base+'/fulfillment', dict(update, state='READY')).status_code == 400  # stale version
    rpc = payment_rpc(order, plan)
    # Canonical contradiction retains the first receipt, sets review, denies fulfillment.
    for item in [rpc.values['eth_getTransactionByHash'], rpc.values['eth_getTransactionReceipt'],
                 *rpc.values['eth_getTransactionReceipt']['logs']]:
        item['blockHash'] = '0x'+'ff'*32
    rpc.values['eth_getBlockByNumber']['hash'] = '0x'+'ff'*32
    app.extensions['test_qday_rpc'].delegate = rpc
    assert post(buyer, base+'/reconcile', {'tx_hash': TX}).status_code == 409
    row = service.fulfillment_orders('merchant')[0]
    assert row['review_required'] and not row['allowed_fulfillment']
    assert b'Settlement requires manual review' in merchant.get('/qday/orders').data
    assert post(merchant, base+'/fulfillment', dict(update, state='READY', version=row['version'])).status_code == 403
    assert service.review_count('admin') == 1
    with pytest.raises(PermissionError): service.review_count('merchant')
    from commerce.operations import owner_operations
    report = owner_operations(service.directory, 'admin', app.extensions['tenant_orders'], qday=service)
    assert report['payments']['qday_manual_review'] == 1


def test_manifest_factory_uses_retained_policy_without_mutating_or_enabling_paypal(checkout, platform, tmp_path, monkeypatch):
    import json
    from types import SimpleNamespace
    from integrations.aevum.checkout_config import configure_qday_checkout
    from integrations.aevum.config import TUSD8, DEFAULT_RPC
    from sqlalchemy import text
    service, quote, _, _ = checkout
    app, _ = platform
    app.extensions['merchant_directory'] = service.directory
    app.extensions['tenant_reservations'] = service.reservations
    path = tmp_path/'approved.json'
    from dataclasses import asdict
    value = dict(version=1, chain_id=44005, asset_contract_address=TUSD8, policy=asdict(service.policy),
        merchant_terms={quote['organization_id']: {'SKU-1': asdict(service.merchant_terms[quote['organization_id']]['SKU-1'])}})
    path.write_text(json.dumps(value))
    config = SimpleNamespace(QDAY_CHECKOUT_MANIFEST=path, APP_BASE_URL='https://ifdeal.tech')
    monkeypatch.setenv('AEVUM_RPC_URL', 'https://untrusted.invalid')
    with pytest.raises(RuntimeError, match='official allowlisted'): configure_qday_checkout(app, service.reservations, config)
    monkeypatch.setenv('AEVUM_RPC_URL', DEFAULT_RPC)
    configure_qday_checkout(app, service.reservations, config)
    with service.engine.connect() as conn:
        assert conn.execute(text('SELECT count(*) FROM qday_goods_terms')).scalar_one() == 0
        assert conn.execute(text('SELECT count(*) FROM aevum_journal_policy')).scalar_one() == 1
    assert 'qday_orders' in app.extensions
    assert app.extensions['tenant_orders'].gateway is None


@pytest.mark.parametrize('change', ['missing-sku', 'stale-version', 'router-recipient'])
def test_unsupported_merchant_terms_are_rejected_before_wallet_signature(http_checkout, change):
    from commerce.qday_orders import MerchantTokenTerms
    app, service, quote, original = http_checkout
    terms = service.merchant_terms[quote['organization_id']]['SKU-1']
    service.merchant_terms = {quote['organization_id']: {
        'OTHER' if change == 'missing-sku' else 'SKU-1': MerchantTokenTerms(
            service.policy.router if change == 'router-recipient' else terms.recipient,
            terms.unit_amount, 2 if change == 'stale-version' else 1)}}
    buyer = actor_client(app, 'buyer')
    view = service.reservations.get('buyer', quote['id'])
    assert not service.quote_supported(view)
    assert buyer.get('/qday/quotes/'+quote['id']).status_code == 400
    assert post(buyer, '/api/qday/quotes/'+quote['id']+'/wallet',
                {'address': original[-2].address}).status_code == 400
    assert b'Review QDay Testnet wallet checkout' not in buyer.get('/reservations').data


def test_self_payment_is_rejected_before_wallet_signature(http_checkout):
    app, service, quote, _ = http_checkout
    terms = service.merchant_terms[quote['organization_id']]['SKU-1']
    assert post(actor_client(app, 'buyer'), '/api/qday/quotes/'+quote['id']+'/wallet',
                {'address': terms.recipient}).status_code == 400
