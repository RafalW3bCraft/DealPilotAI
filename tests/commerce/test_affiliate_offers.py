"""Referral cache timing/fencing tests; synthetic products stay outside merchant tables."""
from sqlalchemy import create_engine

from commerce.affiliate_offers import AffiliateOffers, migrate_affiliate_schema


def cache(tmp_path):
    engine = create_engine(f'sqlite:///{tmp_path}/offers.db')
    migrate_affiliate_schema(engine)
    now = [100000]
    return AffiliateOffers(engine, clock=lambda: now[0]), now


def offer(now):
    return dict(asin='B000TEST01', title='Fixture desk lamp', url='https://www.amazon.com/dp/B000TEST01?tag=fixture-20',
                price='29.95', currency='USD', checked_at=now, expires_at=now+18000, source='AMAZON_AFFILIATE')


def test_due_claim_once_expiry_and_restart(tmp_path):
    store, now = cache(tmp_path)
    owner = store.claim()
    assert owner and store.claim() is None
    assert store.complete(owner, [offer(now[0])]) is True
    assert len(store.active()) == 1
    assert store.claim() is None
    # A new process/store still observes the same due time.
    assert AffiliateOffers(store.engine, clock=lambda: now[0]).claim() is None
    now[0] += 18000
    assert store.active() == []
    assert store.prune_expired() == 1
    assert store.claim()


def test_crashed_old_worker_cannot_overwrite_newer_snapshot(tmp_path):
    store, now = cache(tmp_path)
    old = store.claim()
    now[0] += 121
    new = store.claim()
    assert new and new != old
    assert store.complete(old, [offer(now[0])]) is False
    assert store.complete(new, []) is True
    assert store.active() == []


def test_failure_does_not_extend_prices_or_overwrite_valid_snapshot(tmp_path):
    store, now = cache(tmp_path)
    token = store.claim()
    assert store.complete(token, [offer(now[0])])
    now[0] += 18000
    token = store.claim()
    assert store.fail(token, 'CATALOG_UNAVAILABLE')
    assert store.active() == []
    assert store.claim() is None
    now[0] += 18000
    assert store.claim()


def test_repeated_migration_and_schema_check(tmp_path):
    store, _ = cache(tmp_path)
    migrate_affiliate_schema(store.engine)
    AffiliateOffers(store.engine)
    store.engine.dispose()


def test_ai_quota_survives_failed_or_crashed_jobs(tmp_path):
    store, now = cache(tmp_path)
    first = now[0]
    for _ in range(5):
        token = store.claim()
        assert store.reserve_inference(token)
        now[0] += 121  # A crashed worker cannot refund its consumed request.
    token = store.claim()
    assert not store.reserve_inference(token)
    assert not store.reserve_inference('forged-owner')
    now[0] = first + 86400
    token = store.claim()
    assert store.reserve_inference(token)


def test_unsafe_links_and_forged_cached_fields_fail_closed(tmp_path):
    import pytest
    from sqlalchemy import insert
    from commerce.affiliate_offers import offers
    store, now = cache(tmp_path)
    item = offer(now[0]); item['url'] = 'javascript:alert(1)'
    with pytest.raises(ValueError):
        store.complete(store.claim(), [item])
    # Defense in depth: even a corrupt cache record cannot become an active link.
    with store.engine.begin() as connection:
        connection.execute(insert(offers).values(asin=item['asin'], payload=item, expires_at=item['expires_at']))
    assert store.active() == []
