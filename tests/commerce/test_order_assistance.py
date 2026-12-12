"""Buyer-owned account tools; real local stores, synthetic payment provider."""
import pytest
from sqlalchemy import func, select

from commerce.order_assistance import OrderAssistance
from commerce.service_requests import ServiceRequests
from commerce.support_messages import SupportMessages, messages, conversations
from tests.commerce.test_tenant_orders import checkout, inventory  # noqa: F401
from commerce.merchant_catalog import MerchantCatalog
from tests.commerce.test_merchant_catalog import product


@pytest.fixture
def assistant(checkout):
    directory, _, reservations, orders, _, _, _ = checkout
    return OrderAssistance(reservations, orders, ServiceRequests(directory), SupportMessages(directory))


def paid(checkout):
    _, _, _, orders, gateway, quote, _ = checkout
    order = orders.prepare('buyer', quote['id'])
    orders.dispatch('buyer', order['id'])
    gateway.order['status'] = 'APPROVED'
    result = orders.capture('buyer', order['id'])
    assert result['payment_status'] == 'PAID'
    return result


def test_overview_filters_buyer_ownership_even_for_merchant_and_owner(assistant, checkout):
    quote = checkout[-2]
    record = assistant.overview('buyer')['records'][0]
    assert record['id'] == quote['id'] and record['kind'] == 'reservation'
    assert assistant.overview('merchant')['records'] == []
    assert assistant.overview('platform-owner')['records'] == []
    for actor in ('merchant', 'platform-owner', 'stranger'):
        with pytest.raises(PermissionError):
            assistant.status(actor, 'reservation', quote['id'])


def test_prepared_cancel_is_explicit_versioned_idempotent_and_never_calls_provider(assistant, checkout):
    orders, gateway, quote = checkout[3], checkout[4], checkout[-2]
    order = orders.prepare('buyer', quote['id'])
    with pytest.raises(ValueError):
        assistant.cancel('buyer', 'goods', order['id'], False, 'PREPARED', 1)
    with pytest.raises(ValueError):
        assistant.cancel('buyer', 'goods', order['id'], True, 'PREPARED', 99)
    result = assistant.cancel('buyer', 'goods', order['id'], True, 'PREPARED', 1)
    assert result['facts']['payment_status'] == 'CANCELED'
    assert assistant.cancel('buyer', 'goods', order['id'], True, 'PREPARED', 1)['facts']['payment_status'] == 'CANCELED'
    assert gateway.created == gateway.captured == []


def test_dispatched_payment_cannot_be_canceled_from_assistant(assistant, checkout):
    orders, quote = checkout[3], checkout[-2]
    order = orders.prepare('buyer', quote['id'])
    orders.dispatch('buyer', order['id'])
    current = assistant.status('buyer', 'goods', order['id'])
    assert current['can_cancel'] is False
    with pytest.raises(ValueError):
        assistant.cancel('buyer', 'goods', order['id'], True, 'AWAITING_APPROVAL', current['facts']['version'])
    assert orders.get('buyer', order['id'])['payment_status'] == 'AWAITING_APPROVAL'


def test_refund_request_is_durable_retry_safe_and_not_a_refund(assistant, checkout):
    order = paid(checkout)
    original = checkout[3].get('buyer', order['id'])
    first = assistant.request_support('buyer', 'goods', order['id'], 'refund', 'Please review this order', 'retry-1', True)
    assert first['request_status'] == 'REQUESTED'
    assert first['refund_executed'] is False and first['payment_changed'] is False
    reopened = OrderAssistance(checkout[2], checkout[3], ServiceRequests(checkout[0]), SupportMessages(checkout[0]))
    assert reopened.request_support('buyer', 'goods', order['id'], 'refund', 'Please review this order', 'retry-1', True) == first
    with pytest.raises(ValueError):
        reopened.request_support('buyer', 'goods', order['id'], 'refund', 'Changed reason', 'retry-1', True)
    with checkout[0].engine.connect() as c:
        assert c.execute(select(func.count()).select_from(messages)).scalar_one() == 1
        assert c.execute(select(func.count()).select_from(conversations)).scalar_one() == 1
    assert checkout[3].get('buyer', order['id']) == original


@pytest.mark.parametrize('actor', ['merchant', 'platform-owner', 'stranger'])
def test_support_request_never_infers_ownership_from_accessible_order(assistant, checkout, actor):
    order = paid(checkout)
    with pytest.raises(PermissionError):
        assistant.request_support(actor, 'goods', order['id'], 'refund', 'Review', 'key', True)


def test_unpaid_refund_and_undelivered_return_are_rejected(assistant, checkout):
    quote = checkout[-2]
    order = checkout[3].prepare('buyer', quote['id'])
    with pytest.raises(ValueError):
        assistant.request_support('buyer', 'goods', order['id'], 'refund', 'Review', 'key', True)
    checkout[3].dispatch('buyer', order['id'])
    checkout[4].order['status'] = 'APPROVED'
    checkout[3].capture('buyer', order['id'])
    with pytest.raises(ValueError):
        assistant.request_support('buyer', 'goods', order['id'], 'return', 'Review', 'key', True)


def test_status_omits_sensitive_fields_and_calls_no_model(assistant, checkout):
    result = assistant.status('buyer', 'reservation', checkout[-2]['id'])
    assert result['mode'] == 'verified_account_tools' and result['ai_provider_used'] is False
    assert {'session_hash', 'consent_digest', 'requirements', 'approval_url', 'capture_id'}.isdisjoint(result['facts'])
    assert result['url'].startswith('/reservations/')


@pytest.mark.parametrize('kind,identifier', [('arbitrary', 'ab'*16), ('goods', '../secrets'), ('goods', None)])
def test_reference_contract_fails_closed(assistant, kind, identifier):
    with pytest.raises((ValueError, PermissionError)):
        assistant.status('buyer', kind, identifier)


def test_service_cancel_honors_current_version_and_private_requirements(assistant, checkout):
    directory = checkout[0]
    org = checkout[-2]['organization_id']
    catalog = MerchantCatalog(directory.catalog_accounts('merchant', org))
    catalog.create('merchant', product(sku='SVC-1', offering_type='service', stock=0,
        service_scope='Original local test worksheet', delivery_terms='Fixture only', accepting_orders=True))
    row = assistant.services.create('buyer', 'verified-store', 'SVC-1', 'svc-1', 'Private requirements not sent to AI')
    status = assistant.status('buyer', 'service', row['id'])
    assert 'Private requirements' not in str(status)
    with pytest.raises(ValueError):
        assistant.cancel('buyer', 'service', row['id'], True, 'requested', 2)
    assert assistant.cancel('buyer', 'service', row['id'], True, 'requested', 1)['facts']['state'] == 'canceled'


def test_support_failure_when_merchant_is_suspended_never_mutates_payment(assistant, checkout):
    order = paid(checkout)
    checkout[0].decide('platform-owner', order['organization_id'], 'suspended', 'Local review')
    with pytest.raises(ValueError, match='support is currently unavailable'):
        assistant.request_support('buyer', 'goods', order['id'], 'refund', 'Review', 'key', True)
    assert checkout[3].get('buyer', order['id'])['payment_status'] == 'PAID'


def test_delivered_order_return_request_keeps_delivery_and_payment_unchanged(assistant, checkout):
    order = paid(checkout)
    orders = checkout[3]
    for state in ('PROCESSING', 'READY', 'DELIVERED'):
        current = orders.get('merchant', order['id'])
        orders.fulfill('merchant', order['id'], state, current['version'], 'Synthetic local fulfillment')
    before = orders.get('buyer', order['id'])
    assert assistant.status('buyer', 'goods', order['id'])['can_return_request'] is True
    request = assistant.request_support('buyer', 'goods', order['id'], 'return', 'Please review a return', 'return-1', True)
    assert request['request_status'] == 'REQUESTED' and request['refund_executed'] is False
    assert orders.get('buyer', order['id']) == before
