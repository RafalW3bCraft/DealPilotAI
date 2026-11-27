"""Actual PostgreSQL referral lease concurrency in a generated disposable schema."""
from concurrent.futures import ThreadPoolExecutor
import os
from uuid import uuid4

import pytest
from sqlalchemy import create_engine
from sqlalchemy.engine import make_url

from commerce.affiliate_offers import AffiliateOffers, migrate_affiliate_schema
from tests.commerce.test_affiliate_offers import offer


@pytest.fixture
def postgres_offers():
    raw = os.environ.get('TEST_POSTGRES_URL', '')
    if not raw:
        pytest.skip('TEST_POSTGRES_URL required')
    url = make_url(raw)
    if url.get_backend_name() != 'postgresql' or url.database != 'dealpilot_test':
        pytest.fail('Only expendable dealpilot_test is permitted')
    schema = 'affiliate_test_' + uuid4().hex
    admin = create_engine(url, hide_parameters=True)
    engine = create_engine(url.update_query_dict({'options': '-csearch_path=' + schema}), hide_parameters=True)
    with admin.begin() as connection:
        connection.exec_driver_sql(f'CREATE SCHEMA {schema}')
    try:
        migrate_affiliate_schema(engine)
        yield AffiliateOffers(engine, clock=lambda: 100000)
    finally:
        engine.dispose()
        with admin.begin() as connection:
            connection.exec_driver_sql(f'DROP SCHEMA {schema} CASCADE')
        admin.dispose()


def test_postgres_one_worker_claim_survives_restart(postgres_offers):
    with ThreadPoolExecutor(max_workers=4) as pool:
        owners = list(pool.map(lambda _: postgres_offers.claim(), range(4)))
    owner = [x for x in owners if x]
    assert len(owner) == 1
    assert postgres_offers.complete(owner[0], [offer(100000)])
    restarted = AffiliateOffers(postgres_offers.engine, clock=lambda: 100000)
    assert restarted.claim() is None
    assert restarted.active()[0]['price'] == '29.95'


def test_postgres_schema_repeat_and_expired_worker_fencing(postgres_offers):
    migrate_affiliate_schema(postgres_offers.engine)
    old = postgres_offers.claim()
    postgres_offers.clock = lambda: 100121
    new = postgres_offers.claim()
    assert postgres_offers.complete(old, [offer(100121)]) is False
    assert postgres_offers.complete(new, [offer(100121)])
    assert len(postgres_offers.active()) == 1
