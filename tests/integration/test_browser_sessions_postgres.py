"""Real isolated PostgreSQL session lifecycle and contention checks."""
import os
from concurrent.futures import ThreadPoolExecutor
from uuid import uuid4

import pytest
from sqlalchemy.engine import make_url

from commerce.browser_sessions import BrowserSessionStore, SessionConflict


def test_postgres_session_restart_and_competing_updates():
    url = os.environ.get('TEST_POSTGRES_URL', '')
    if not url:
        pytest.skip('TEST_POSTGRES_URL required')
    parsed = make_url(url)
    if parsed.get_backend_name() != 'postgresql' or parsed.database != 'dealpilot_test':
        pytest.fail('Only an expendable dealpilot_test PostgreSQL database is allowed')
    secret = 'isolated-test-key-' + uuid4().hex
    store = BrowserSessionStore(url, secret)
    token, version = store.create({'actor_id': uuid4().hex})
    def save(number):
        try:
            store.save(token, version, {'winner': number})
            return True
        except SessionConflict:
            return False
    try:
        with ThreadPoolExecutor(max_workers=4) as pool:
            assert list(pool.map(save, range(4))).count(True) == 1
        again = BrowserSessionStore(url, secret)
        try:
            assert again.load(token) == store.load(token)
            again.revoke(token)
            assert store.load(token) is None
        finally:
            again.close()
    finally:
        store.revoke(token)
        store.close()
