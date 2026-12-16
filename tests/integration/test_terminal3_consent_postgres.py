"""Opt-in consent storage, real disposable PostgreSQL, synthetic local accounts."""
from concurrent.futures import ThreadPoolExecutor

import pytest
from sqlalchemy import text

from commerce.terminal3_consent import QuoteConsents, migrate_consents
from tests.integration.test_terminal3_procurement_postgres import AGENT, held
from tests.integration.test_tenant_reservations_postgres import postgres_inventory  # noqa: F401


@pytest.fixture
def buyer(postgres_inventory):
    _, _, reservations = postgres_inventory
    migrate_consents(reservations.engine)
    quote_id = held(reservations)['id']
    buyer = QuoteConsents(reservations, agent_did=AGENT)
    preview = buyer.preview('buyer', quote_id)
    return buyer, quote_id, {'commitment': preview['quote']['commitment'], 'consent': True, 'expected_agent': AGENT}


def test_buyer_reviews_then_confirms_once_across_connections_and_can_withdraw(buyer):
    gate, quote, approval = buyer
    with pytest.raises(PermissionError):
        gate.check('buyer', quote)
    with ThreadPoolExecutor(max_workers=3) as pool:
        receipts = list(pool.map(lambda _: gate.confirm('buyer', quote, **approval), range(4)))
    assert all(row == receipts[0] for row in receipts)
    r = gate.reservations
    r.engine.dispose()
    migrate_consents(r.engine)
    restored = QuoteConsents(r, agent_did=AGENT)
    receipt = restored.check('buyer', quote)
    assert receipt == receipts[0]
    assert receipt['invocation_authorized'] is False and receipt['operation'] == 'check'
    assert set(receipt) == {'quote_id', 'commitment', 'agent_did', 'consented_at', 'expires_at',
                            'revoked_at', 'operation', 'invocation_authorized'}

    replacement = QuoteConsents(r, agent_did='did:t3n:' + '03'*20)
    with pytest.raises(ValueError):
        replacement.check('buyer', quote)
    with pytest.raises(ValueError):
        replacement.confirm('buyer', quote, **{**approval, 'expected_agent': replacement.agent_did})
    withdrawn = replacement.revoke('buyer', quote)
    assert withdrawn['revoked_at'] is not None and withdrawn == restored.revoke('buyer', quote)
    with pytest.raises(ValueError):
        restored.confirm('buyer', quote, **approval)
    with pytest.raises(ValueError):
        restored.check('buyer', quote)
    with r.engine.connect() as conn:
        assert conn.scalar(text('SELECT count(*) FROM terminal3_quote_consents')) == 1
        assert conn.scalar(text("SELECT count(*) FROM platform_audit_events WHERE operation IN "
                                "('t3_quote_check_consented','t3_quote_check_revoked')")) == 2
    assert r.get('buyer', quote)['status'] == 'HELD'
    assert r.get('buyer', quote)['payment_status'] == 'UNPAID'


@pytest.mark.parametrize('field,value', [('consent', 1), ('consent', False), ('expected_agent', 'did:t3n:' + '03'*20),
                                         ('commitment', 'a'*64)])
def test_no_creation_for_mismatched_approval(buyer, field, value):
    gate, quote, approval = buyer
    with pytest.raises(ValueError):
        gate.confirm('buyer', quote, **{**approval, field: value})
    with pytest.raises(PermissionError):
        gate.check('buyer', quote)


@pytest.mark.parametrize('actor', ['merchant', 'admin', 'another'])
def test_site_consent_is_buyer_owned(buyer, actor):
    gate, quote, approval = buyer
    receipt = gate.confirm('buyer', quote, **approval)
    for operation in (lambda: gate.preview(actor, quote), lambda: gate.confirm(actor, quote, **approval),
                      lambda: gate.revoke(actor, quote), lambda: gate.check(actor, quote)):
        with pytest.raises(PermissionError):
            operation()
    assert gate.check('buyer', quote) == receipt


@pytest.mark.parametrize('withdrawal', ['expired', 'canceled', 'price_changed'])
def test_existing_consent_rechecks_merchant_or_quote_state_and_revocation_remains_available(
        buyer, postgres_inventory, withdrawal):
    from tests.commerce.test_merchant_catalog import product
    gate, quote, approval = buyer
    receipt = gate.confirm('buyer', quote, **approval)
    if withdrawal == 'expired':
        gate.reservations.clock = lambda: receipt['expires_at']
    elif withdrawal == 'canceled':
        gate.reservations.cancel('buyer', quote)
    else:
        postgres_inventory[1].upsert('merchant', [product(stock=1, price='13.00')])
    with pytest.raises(ValueError):
        gate.check('buyer', quote)
    assert gate.revoke('buyer', quote)['revoked_at'] is not None


def test_migration_rolls_back_untracked_existing_table_and_rejects_checksum_change(postgres_inventory):
    from sqlalchemy.exc import ProgrammingError
    engine = postgres_inventory[0].engine
    with engine.begin() as conn:
        conn.exec_driver_sql('CREATE TABLE terminal3_quote_consents (unrelated integer)')
    with pytest.raises(ProgrammingError):
        migrate_consents(engine)
    with engine.begin() as conn:
        assert conn.scalar(text('SELECT count(*) FROM platform_migration_checksums WHERE version=18')) == 0
        conn.exec_driver_sql('DROP TABLE terminal3_quote_consents')
    migrate_consents(engine)
    with engine.begin() as conn:
        conn.execute(text("UPDATE platform_migration_checksums SET checksum='invalid' WHERE version=18"))
    with pytest.raises(RuntimeError, match='mismatch'):
        migrate_consents(engine)


def test_consent_storage_requires_the_reviewed_database_and_agent(postgres_inventory):
    from sqlalchemy import create_engine
    other = create_engine('sqlite://')
    try:
        with pytest.raises(ValueError, match='PostgreSQL'):
            migrate_consents(other)
    finally:
        other.dispose()
    with pytest.raises(ValueError):
        QuoteConsents(postgres_inventory[2], agent_did='unverified alias')


def test_retry_during_clock_rollback_is_rejected(buyer):
    gate, quote, approval = buyer
    created = gate.preview('buyer', quote)['valid_from_secs']
    gate.reservations.clock = lambda: created + 10
    gate.confirm('buyer', quote, **approval)
    gate.reservations.clock = lambda: created + 9
    with pytest.raises(ValueError):
        gate.confirm('buyer', quote, **approval)
    with pytest.raises(ValueError):
        gate.check('buyer', quote)


def test_withdrawal_validates_identifiers_before_sql(buyer):
    gate, _, _ = buyer
    for invalid in ({}, 123, '', 'A'*32):
        with pytest.raises(ValueError, match='quote identifier'):
            gate.revoke('buyer', invalid)
