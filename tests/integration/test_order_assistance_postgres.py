"""Real disposable PostgreSQL with synthetic QDay receipt data; no chain writes."""
import pytest
from sqlalchemy import func, select

from commerce.order_assistance import OrderAssistance
from commerce.service_requests import ServiceRequests
from commerce.support_messages import SupportMessages, messages
from commerce.tenant_orders import TenantOrders
from tests.integration.test_qday_goods_orders_postgres import (  # noqa: F401
    checkout, binding, postgres_inventory, authorized, payment_rpc, TX,
)
from tests.integration.test_aevum_wallet_proofs_postgres import SESSION


def test_qday_account_status_and_support_keep_financial_rail_separate(checkout):
    qday, _, _, original = checkout
    directory, _, reservations, *_ = original
    orders = TenantOrders(reservations)
    tools = OrderAssistance(reservations, orders,
                            ServiceRequests(directory, create_schema=False),
                            SupportMessages(directory, create_schema=False), qday=qday)
    order, plan = authorized(checkout)
    before = tools.status('buyer', 'qday', order['id'])
    assert before['facts']['payment_status'] == 'CAPTURE_PENDING'
    assert before['can_cancel'] is before['fresh_chain_check'] is False
    assert {'consent_digest', 'payer', 'recipient', 'requirements'}.isdisjoint(before['facts'])
    with pytest.raises(ValueError):
        tools.cancel('buyer', 'qday', order['id'], True, 'CAPTURE_PENDING', before['facts']['version'])
    with pytest.raises(PermissionError):
        tools.status('merchant', 'qday', order['id'])
    with pytest.raises(PermissionError):
        tools.status('buyer', 'goods', order['id'])
    assert orders.list_for('buyer') == []
    paid = qday.reconcile('buyer', order['id'], TX, payment_rpc(order, plan))
    first = tools.request_support('buyer', 'qday', order['id'], 'refund', 'Please review test tokens', 'qday-review', True)
    second = tools.request_support('buyer', 'qday', order['id'], 'refund', 'Please review test tokens', 'qday-review', True)
    assert first == second and first['refund_executed'] is first['payment_changed'] is False
    assert qday.get('buyer', order['id']) == paid
    with directory.engine.connect() as c:
        assert c.execute(select(func.count()).select_from(messages)).scalar_one() == 1


def test_wallet_authorization_wins_over_stale_assistant_cancellation(checkout, monkeypatch):
    qday, quote, challenge, original = checkout
    directory, catalog, reservations, *_ = original
    tools = OrderAssistance(reservations, TenantOrders(reservations),
                            ServiceRequests(directory, create_schema=False),
                            SupportMessages(directory, create_schema=False), qday=qday)
    order = qday.prepare('buyer', SESSION, quote['id'], challenge['id'])
    before = tools.status('buyer', 'qday', order['id'])
    assert before['can_cancel']
    read = tools.status
    def authorize_after_read(*args):
        result = read(*args)
        qday.authorize('buyer', SESSION, order['id'], order['consent_digest'])
        return result
    monkeypatch.setattr(tools, 'status', authorize_after_read)
    with pytest.raises(ValueError):
        tools.cancel('buyer', 'qday', order['id'], True, 'PREPARED', before['facts']['version'])
    assert qday.get('buyer', order['id'])['payment_status'] == 'CAPTURE_PENDING'
    assert catalog.products('merchant')[0].stock == 1
    assert directory.published_products('pg-store')[0].stock == 0
