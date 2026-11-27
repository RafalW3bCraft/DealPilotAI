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
