"""Optional PostgreSQL mapping test; requires an expendable dealpilot_test DB."""
import os
from concurrent.futures import ThreadPoolExecutor
from uuid import uuid4

import pytest
from sqlalchemy.engine import make_url

from commerce.shopper_identity import ShopperIdentityStore


def test_postgres_identity_persistence_and_concurrency():
    url = os.getenv('TEST_POSTGRES_URL', '')
    if not url:
        pytest.skip('TEST_POSTGRES_URL not configured')
    parsed = make_url(url)
    if parsed.get_backend_name() != 'postgresql' or parsed.database != 'dealpilot_test':
        pytest.fail('TEST_POSTGRES_URL must point to an expendable dealpilot_test database')
    store = ShopperIdentityStore(url)
    subject = 'test-' + uuid4().hex
    try:
        with ThreadPoolExecutor(max_workers=6) as pool:
            ids = list(pool.map(lambda _: store.resolve_verified_subject(
                'firebase', 'test-project', subject), range(12)))
        assert len(set(ids)) == 1
        again = ShopperIdentityStore(url)
        try:
            assert again.resolve_verified_subject('firebase', 'test-project', subject) == ids[0]
            assert again.resolve_verified_subject('firebase', 'other-project', subject) != ids[0]
        finally:
            again.close()
    finally:
        store.close()


def test_postgres_competing_guest_order_claims():
    from pathlib import Path
    from commerce.cart_service import CartService
    from commerce.catalog import Catalog
    from commerce.guest_order_claims import GuestOrderClaims
    from commerce.schemas import CartItem
    from commerce.storage import CommerceStorage
    from tests.commerce.test_cart_service import FakeConfig

    url = os.getenv('TEST_POSTGRES_URL', '')
    if not url:
        pytest.skip('TEST_POSTGRES_URL not configured')
    parsed = make_url(url)
    if parsed.get_backend_name() != 'postgresql' or parsed.database != 'dealpilot_test':
        pytest.fail('TEST_POSTGRES_URL must point to an expendable dealpilot_test database')
    storage = CommerceStorage(url)
    actor = uuid4().hex
    catalog = Catalog(Path(__file__).resolve().parents[2] / 'config/merchant_catalog.json')
    quote = CartService(catalog, storage, FakeConfig()).create_quote(actor, [CartItem(sku='DP-LAMP-001', quantity=1)])
    attempt = storage.create_checkout_attempt(storage.get_quote(quote.quote_id).id, actor, uuid4().hex, 'ORDER_CREATED')
    claims = GuestOrderClaims(storage.engine)
    def claim(shopper):
        try:
            return claims.claim(attempt.id, actor, shopper)
        except PermissionError:
            return False
    with ThreadPoolExecutor(max_workers=2) as pool:
        results = list(pool.map(claim, ['shopper-one', 'shopper-two']))
    assert results.count(True) == 1
    assert sum(claims.has_access(attempt.id, name) for name in ['shopper-one', 'shopper-two']) == 1
    assert storage.get_attempt(attempt.id).buyer_id == actor
    storage.engine.dispose()
