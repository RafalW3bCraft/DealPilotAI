"""Real disposable PostgreSQL; synthetic merchant/quotes, no T3 or funds."""
import pytest
from sqlalchemy import select, update

from commerce.terminal3_procurement import prepare_policy
from tests.commerce.test_merchant_catalog import product
from commerce.tenant_reservations import goods_quotes, inventory_holds, tenant_orders
from tests.integration.test_tenant_reservations_postgres import postgres_inventory  # noqa: F401

AGENT = 'did:t3n:' + '02' * 20

def held(reservations):
    quote = reservations.quote('buyer', 'pg-store', 'SKU-1', 1, 't3-quote')
    return reservations.reserve('buyer', quote['id'])


def test_real_held_quote_generates_private_policy_without_changing_financial_state(postgres_inventory):
    directory, _, reservations = postgres_inventory
    quote = held(reservations)
    with directory.engine.connect() as conn:
        before = [conn.execute(select(t)).mappings().all() for t in (goods_quotes, inventory_holds, tenant_orders)]
    first = prepare_policy(reservations, 'buyer', quote['id'], agent_did=AGENT, budget_minor=1200)
    assert first['quote']['total_minor'] == 1250
    assert first['quote']['currency'] == 'USD'
    assert first['max_total_minor'] == 1200  # Over-budget policy still returns only false in TEE.
    assert len(first['quote']['commitment']) == 64
    assert first['valid_until_secs'] == quote['expires_at']
    reservations.clock = lambda: first['valid_from_secs'] + 1
    assert prepare_policy(reservations, 'buyer', quote['id'], agent_did=AGENT, budget_minor=1200) == first
    with directory.engine.connect() as conn:
        assert before == [conn.execute(select(t)).mappings().all() for t in (goods_quotes, inventory_holds, tenant_orders)]


@pytest.mark.parametrize('actor', ['merchant', 'admin', 'other-buyer'])
def test_staff_and_other_buyers_cannot_prepare_someone_elses_private_policy(postgres_inventory, actor):
    _, _, reservations = postgres_inventory
    quote = held(reservations)
    with pytest.raises(PermissionError):
        prepare_policy(reservations, actor, quote['id'], agent_did=AGENT, budget_minor=1500)


@pytest.mark.parametrize('state', ['unheld', 'canceled', 'expired', 'changed'])
def test_no_private_policy_for_unheld_expired_canceled_or_changed_quote(postgres_inventory, state):
    _, catalog, reservations = postgres_inventory
    quote = reservations.quote('buyer', 'pg-store', 'SKU-1', 1, 't3-quote')
    if state != 'unheld':
        reservations.reserve('buyer', quote['id'])
    if state == 'canceled':
        reservations.cancel('buyer', quote['id'])
    elif state == 'expired':
        reservations.clock = lambda: quote['expires_at']
    elif state == 'changed':
        catalog.upsert('merchant', [product(stock=1, price='13.00')])
    with pytest.raises(ValueError):
        prepare_policy(reservations, 'buyer', quote['id'], agent_did=AGENT, budget_minor=1500)


@pytest.mark.parametrize('budget', [True, -1, 1.5, '1500', 1_000_000_000_001])
def test_budget_must_be_bounded_integer(postgres_inventory, budget):
    _, _, reservations = postgres_inventory
    quote = held(reservations)
    with pytest.raises(ValueError):
        prepare_policy(reservations, 'buyer', quote['id'], agent_did=AGENT, budget_minor=budget)


def test_did_is_validated_not_derived_and_policy_is_not_website_linking(postgres_inventory):
    _, _, reservations = postgres_inventory
    quote = held(reservations)
    for invalid in ['wallet', 'did:t3n:'+'FF'*20, '0x'+'a'*64]:
        with pytest.raises(ValueError):
            prepare_policy(reservations, 'buyer', quote['id'], agent_did=invalid, budget_minor=1500)
    assert prepare_policy(reservations, 'buyer', quote['id'], agent_did=AGENT, budget_minor=0)['max_total_minor'] == 0


def test_corrupt_stored_total_is_rejected_without_changing_order_state(postgres_inventory):
    directory, _, reservations = postgres_inventory
    quote = held(reservations)
    with directory.engine.begin() as conn:
        row = conn.execute(select(goods_quotes).where(goods_quotes.c.id == quote['id'])).mappings().one()
        conn.execute(update(goods_quotes).where(goods_quotes.c.id == quote['id']).values(
            snapshot={**row['snapshot'], 'total': '0.01'}))
    with pytest.raises(ValueError, match='Exact supported quote total'):
        prepare_policy(reservations, 'buyer', quote['id'], agent_did=AGENT, budget_minor=1500)
    assert reservations.get('buyer', quote['id'])['payment_status'] == 'UNPAID'
