"""Tenant payment lifecycle with provider doubles; never live settlement evidence."""
from copy import deepcopy

import pytest

from commerce.tenant_orders import TenantOrders
from tests.commerce.test_tenant_reservations import inventory  # noqa: F401


class SandboxGateway:
    def __init__(self, order_id='SANDBOXORDER123'):
        self.order_id = order_id
        self.order = None
        self.created, self.captured = [], []
        self.fail_create = self.fail_capture = False

    def create_order(self, **kwargs):
        self.created.append(kwargs)
        self.order = {'id': self.order_id, 'status': 'CREATED', 'intent': 'CAPTURE',
                      'purchase_units': deepcopy(kwargs['purchase_units']),
                      'links': [{'rel': 'approve', 'href': 'https://www.sandbox.paypal.com/checkoutnow?token=SANDBOXORDER123'}]}
        if self.fail_create:
            raise TimeoutError('Ambiguous remote outcome')
        return deepcopy(self.order)

    def get_order(self, identifier):
        assert identifier == self.order['id']
        return deepcopy(self.order)

    def capture_order(self, identifier, request_id):
        assert identifier == self.order['id']
        self.captured.append(request_id)
        self.order['status'] = 'COMPLETED'
        unit = self.order['purchase_units'][0]
        unit['payments'] = {'captures': [{'id': 'CAPTURE123', 'status': 'COMPLETED',
            'amount': deepcopy(unit['amount']), 'final_capture': True}]}
        if self.fail_capture:
            raise TimeoutError('Response lost after capture')
        return deepcopy(self.order)


@pytest.fixture
def checkout(inventory):
    directory, catalog, reservations, org, clock = inventory
    gateway = SandboxGateway()
    service = TenantOrders(reservations, gateway=gateway, recipients={org: 'MERCHANT12345'})
    quote = reservations.quote('buyer', 'verified-store', 'SKU-1', 1, 'goods')
    reservations.reserve('buyer', quote['id'])
    return directory, catalog, reservations, service, gateway, quote, clock


def test_disabled_payment_cannot_convert_a_hold(checkout):
    directory, _, reservations, _, _, quote, _ = checkout
    with pytest.raises(ValueError, match='disabled'):
        TenantOrders(reservations).prepare('buyer', quote['id'])
    assert directory.published_products('verified-store')[0].stock == 1
    assert reservations.get('buyer', quote['id'])['status'] == 'HELD'


def test_prepare_binds_recipient_quote_and_transfers_hold_exactly_once(checkout):
    directory, _, reservations, orders, gateway, quote, _ = checkout
    first = orders.prepare('buyer', quote['id'])
    assert orders.prepare('buyer', quote['id']) == first
    assert first['payment_status'] == 'PREPARED' and first['fulfillment_state'] == 'UNFULFILLED'
    assert directory.published_products('verified-store')[0].stock == 1
    assert reservations.get('buyer', quote['id'])['order_id'] == first['id']
    with pytest.raises(ValueError):
        reservations.cancel('buyer', quote['id'])
    created = orders.dispatch('buyer', first['id'])
    assert created['payment_status'] == 'AWAITING_APPROVAL'
    assert gateway.created[0]['purchase_units'] == [{'reference_id': first['id'],
        'custom_id': first['id'], 'invoice_id': first['id'], 'payee': {'merchant_id': 'MERCHANT12345'},
        'amount': {'value': '12.50', 'currency_code': 'USD'}}]
    assert orders.dispatch('buyer', first['id'])['id'] == first['id']
    assert len(gateway.created) == 1


def test_unknown_create_retains_stock_after_expiry_without_blind_retry(checkout):
    directory, catalog, reservations, orders, gateway, quote, clock = checkout
    order = orders.prepare('buyer', quote['id'])
    gateway.fail_create = True
    result = orders.dispatch('buyer', order['id'])
    assert result['payment_status'] == 'REQUIRES_REVIEW'
    clock[0] = quote['expires_at'] + 100
    assert reservations.expire() == 0
    assert directory.published_products('verified-store')[0].stock == 1
    with pytest.raises(ValueError):
        catalog.adjust_stock('merchant', 'SKU-1', -2, 'Cannot remove retained inventory')
    assert orders.dispatch('buyer', order['id'])['payment_status'] == 'REQUIRES_REVIEW'
    assert len(gateway.created) == 1
    with pytest.raises(ValueError):
        orders.cancel_prepared('buyer', order['id'])


def test_buyer_approval_and_authoritative_capture_consume_stock_once(checkout):
    directory, catalog, _, orders, gateway, quote, _ = checkout
    order = orders.prepare('buyer', quote['id'])
    orders.dispatch('buyer', order['id'])
    assert orders.capture('buyer', order['id'])['payment_status'] == 'AWAITING_APPROVAL'
    assert gateway.captured == []
    gateway.order['status'] = 'APPROVED'
    paid = orders.capture('buyer', order['id'])
    assert paid['payment_status'] == 'PAID' and paid['capture_id'] == 'CAPTURE123'
    assert paid['fulfillment_state'] == 'UNFULFILLED'
    assert catalog.products('merchant')[0].stock == 1
    assert directory.published_products('verified-store')[0].stock == 1
    assert orders.capture('buyer', order['id']) == paid
    inspected = orders.reconcile('merchant', order['id'])
    assert inspected['capture_id'] == paid['capture_id']
    assert inspected['payment_status'] == 'PAID' and inspected['allowed_fulfillment'] == ['PROCESSING']
    assert len(gateway.captured) == 1


def test_capture_timeout_reconciles_after_restart_without_recapture(checkout):
    directory, catalog, reservations, orders, gateway, quote, clock = checkout
    order = orders.prepare('buyer', quote['id'])
    orders.dispatch('buyer', order['id'])
    gateway.order['status'] = 'APPROVED'
    gateway.fail_capture = True
    assert orders.capture('buyer', order['id'])['payment_status'] == 'REQUIRES_REVIEW'
    clock[0] = quote['expires_at'] + 1
    assert reservations.expire() == 0
    assert catalog.products('merchant')[0].stock == 2
    assert directory.published_products('verified-store')[0].stock == 1
    restarted = TenantOrders(reservations, gateway=gateway, recipients={})
    assert restarted.reconcile('buyer', order['id'])['payment_status'] == 'PAID'
    assert len(gateway.captured) == 1 and catalog.products('merchant')[0].stock == 1


@pytest.mark.parametrize('tamper', ['merchant', 'total', 'currency', 'binding', 'capture_amount',
                                  'pending_capture', 'extra_unit', 'extra_capture', 'order_id', 'final_capture'])
def test_untrusted_or_mismatched_provider_results_never_mark_paid(checkout, tamper):
    _, catalog, _, orders, gateway, quote, _ = checkout
    order = orders.prepare('buyer', quote['id'])
    orders.dispatch('buyer', order['id'])
    gateway.order['status'] = 'APPROVED'
    gateway.capture_order(gateway.order['id'], 'outside-test-control')
    unit = gateway.order['purchase_units'][0]
    if tamper == 'merchant': unit['payee']['merchant_id'] = 'WRONGPAYEE123'
    if tamper == 'total': unit['amount']['value'] = '0.01'
    if tamper == 'currency': unit['amount']['currency_code'] = 'EUR'
    if tamper == 'binding': unit['custom_id'] = 'other-invoice'
    if tamper == 'capture_amount': unit['payments']['captures'][0]['amount']['value'] = '0.01'
    if tamper == 'pending_capture': unit['payments']['captures'][0]['status'] = 'PENDING'
    if tamper == 'extra_unit': gateway.order['purchase_units'].append(deepcopy(unit))
    if tamper == 'extra_capture': unit['payments']['captures'].append(deepcopy(unit['payments']['captures'][0]))
    if tamper == 'order_id': gateway.order['id'] = 'SUBSTITUTEDORDER'
    if tamper == 'final_capture': unit['payments']['captures'][0]['final_capture'] = False
    assert orders.reconcile('buyer', order['id'])['payment_status'] == 'REQUIRES_REVIEW'
    assert catalog.products('merchant')[0].stock == 2


def test_authorization_and_manual_fulfillment_remain_independent(checkout):
    _, _, _, orders, gateway, quote, _ = checkout
    order = orders.prepare('buyer', quote['id'])
    for actor in ['attacker', 'platform-owner']:
        with pytest.raises(PermissionError): orders.get(actor, order['id'])
    with pytest.raises(PermissionError): orders.dispatch('merchant', order['id'])
    with pytest.raises(PermissionError): orders.capture('merchant', order['id'])
    with pytest.raises(PermissionError): orders.fulfill('merchant', order['id'], 'PROCESSING', 1, 'Start')
    orders.dispatch('buyer', order['id'])
    gateway.order['status'] = 'APPROVED'
    paid = orders.capture('buyer', order['id'])
    with pytest.raises(PermissionError):
        orders.fulfill('buyer', order['id'], 'PROCESSING', paid['version'], 'Start')
    changed = orders.fulfill('merchant', order['id'], 'PROCESSING', paid['version'], 'Accepted for manual handling')
    with pytest.raises(ValueError):
        orders.fulfill('merchant', order['id'], 'READY', paid['version'], 'Stale form')
    ready = orders.fulfill('merchant', order['id'], 'READY', changed['version'], 'Prepared')
    delivered = orders.fulfill('merchant', order['id'], 'DELIVERED', ready['version'], 'Handoff recorded')
    completed = orders.fulfill('buyer', order['id'], 'COMPLETED', delivered['version'], 'Received')
    assert completed['payment_status'] == 'PAID'
    assert completed['fulfillment_state'] == 'COMPLETED'


def test_prepared_cancel_releases_without_a_remote_request(checkout):
    directory, _, _, orders, gateway, quote, _ = checkout
    order = orders.prepare('buyer', quote['id'])
    assert orders.cancel_prepared('buyer', order['id'])['payment_status'] == 'CANCELED'
    assert orders.cancel_prepared('buyer', order['id'])['payment_status'] == 'CANCELED'
    assert directory.published_products('verified-store')[0].stock == 2
    assert gateway.created == []


@pytest.mark.parametrize('provider_state', ['CREATED', 'PAYER_ACTION_REQUIRED', 'APPROVED'])
def test_unpaid_reconciliation_does_not_disable_normal_buyer_capture(checkout, provider_state):
    _, _, _, orders, gateway, quote, _ = checkout
    order = orders.prepare('buyer', quote['id'])
    orders.dispatch('buyer', order['id'])
    gateway.order['status'] = provider_state
    observed = orders.reconcile('buyer', order['id'])
    assert observed['payment_status'] == 'AWAITING_APPROVAL' and observed['can_capture']
    assert gateway.captured == []
    gateway.order['status'] = 'APPROVED'
    assert orders.capture('buyer', order['id'])['payment_status'] == 'PAID'


def test_prepared_abandonment_expires_but_unknown_dispatched_payment_does_not(checkout):
    directory, _, reservations, orders, gateway, quote, clock = checkout
    order = orders.prepare('buyer', quote['id'])
    clock[0] = quote['expires_at']
    assert orders.get('buyer', order['id'])['payment_status'] == 'EXPIRED'
    assert directory.published_products('verified-store')[0].stock == 2
    assert orders.dispatch('buyer', order['id'])['payment_status'] == 'CANCELED'
    assert gateway.created == []
    # A new buyer's un-dispatched order can also be cleaned up after a restart.
    clock[0] += 1
    second_quote = reservations.quote('another-buyer', 'verified-store', 'SKU-1', 1, 'next')
    reservations.reserve('another-buyer', second_quote['id'])
    second = orders.prepare('another-buyer', second_quote['id'])
    clock[0] = second_quote['expires_at'] + 1
    restarted = TenantOrders(reservations)
    assert restarted.expire_prepared() == 1
    assert restarted.expire_prepared() == 0
    assert restarted.get('another-buyer', second['id'])['payment_status'] == 'CANCELED'


def test_capture_proof_cannot_be_reused_for_another_order(checkout):
    _, catalog, reservations, orders, gateway, quote, _ = checkout
    first = orders.prepare('buyer', quote['id'])
    orders.dispatch('buyer', first['id'])
    gateway.order['status'] = 'APPROVED'
    assert orders.capture('buyer', first['id'])['payment_status'] == 'PAID'
    second_quote = reservations.quote('second-buyer', 'verified-store', 'SKU-1', 1, 'second')
    reservations.reserve('second-buyer', second_quote['id'])
    second_gateway = SandboxGateway(order_id='SANDBOXORDER456')
    second_service = TenantOrders(reservations, gateway=second_gateway, recipients=dict(orders.recipients))
    second = second_service.prepare('second-buyer', second_quote['id'])
    second_service.dispatch('second-buyer', second['id'])
    second_gateway.order['status'] = 'APPROVED'
    # The doubled provider reuses CAPTURE123; its unique constraint rolls back
    # the second stock decrement and keeps the second order reserved for review.
    result = second_service.capture('second-buyer', second['id'])
    assert result['payment_status'] == 'REQUIRES_REVIEW'
    assert catalog.products('merchant')[0].stock == 1
    assert orders.get('buyer', first['id'])['payment_status'] == 'PAID'


def test_other_merchants_and_viewers_cannot_dispatch_capture_or_fulfill(checkout):
    from sqlalchemy import insert
    from commerce.merchant_directory import platform_memberships
    directory, _, _, orders, _, quote, _ = checkout
    directory.apply('other-merchant', 'Other shop', 'other-shop')
    order = orders.prepare('buyer', quote['id'])
    with directory.engine.begin() as connection:
        connection.execute(insert(platform_memberships).values(actor_id='viewer',
            organization_id=order['organization_id'], role='viewer'))
    assert orders.get('viewer', order['id'])['can_dispatch'] is False
    assert orders.get('viewer', order['id'])['can_reconcile'] is False
    for actor in ['other-merchant', 'viewer']:
        if actor == 'other-merchant':
            with pytest.raises(PermissionError): orders.get(actor, order['id'])
        with pytest.raises(PermissionError): orders.dispatch(actor, order['id'])
        with pytest.raises(PermissionError): orders.capture(actor, order['id'])
        with pytest.raises(PermissionError): orders.reconcile(actor, order['id'])
        with pytest.raises(PermissionError): orders.cancel_prepared(actor, order['id'])


@pytest.mark.parametrize('link', ['https://www.sandbox.paypal.com.attacker.test/checkoutnow',
                               'https://attacker.test/checkoutnow', 'javascript:alert(1)',
                               'https://www.paypal.com/checkoutnow',
                               'https://www.sandbox.paypal.com@attacker.test/checkoutnow'])
def test_untrusted_approval_links_fail_closed(checkout, monkeypatch, link):
    _, _, _, orders, gateway, quote, _ = checkout
    create = gateway.create_order
    def malicious(**kwargs):
        response = create(**kwargs)
        response['links'][0]['href'] = link
        return response
    monkeypatch.setattr(gateway, 'create_order', malicious)
    order = orders.prepare('buyer', quote['id'])
    observed = orders.dispatch('buyer', order['id'])
    assert observed['payment_status'] == 'REQUIRES_REVIEW'
    assert observed['approval_url'] is None
