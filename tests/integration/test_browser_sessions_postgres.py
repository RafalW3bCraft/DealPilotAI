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


@pytest.mark.parametrize('backend', ['sqlite', 'postgresql'])
def test_guest_cutover_has_one_winner_across_workers(tmp_path, backend):
    import time
    from sqlalchemy import delete
    from commerce.browser_sessions import legacy_guest_cutovers
    url = f'sqlite:///{tmp_path}/cutover.db'
    if backend == 'postgresql':
        url = os.environ.get('TEST_POSTGRES_URL', '')
        if not url:
            pytest.skip('TEST_POSTGRES_URL required')
        parsed = make_url(url)
        if parsed.get_backend_name() != 'postgresql' or parsed.database != 'dealpilot_test':
            pytest.fail('Only expendable dealpilot_test PostgreSQL is allowed')
    secret = 'isolated-cutover-key-' + uuid4().hex
    stores = [BrowserSessionStore(url, secret), BrowserSessionStore(url, secret)]
    actor = uuid4().hex
    deadline = int(time.time()) + 600
    def convert(number):
        try:
            return stores[number % 2].migrate_guest(actor, 'fresh-csrf', deadline=deadline)[0]
        except SessionConflict:
            return None
    tokens = []
    try:
        with ThreadPoolExecutor(max_workers=4) as pool:
            tokens = [token for token in pool.map(convert, range(4)) if token]
        assert len(tokens) == 1
        assert stores[1].load(tokens[0])[0] == {'actor_id': actor, 'csrf_token': 'fresh-csrf'}
        stores[0].revoke(tokens[0])
        # A differently signed old cookie with the same actor cannot restore ownership.
        with pytest.raises(SessionConflict):
            stores[1].migrate_guest(actor, 'another-csrf', deadline=deadline)
        # Expiry of the new session does not remove the replay-prevention journal.
        stores[0].clock = lambda: deadline + 4000
        stores[0].purge_expired()
        with pytest.raises(SessionConflict):
            stores[1].migrate_guest(actor, 'later-csrf', deadline=deadline)
    finally:
        for token in tokens:
            stores[0].revoke(token)
        import hashlib
        with stores[0].engine.begin() as connection:
            connection.execute(delete(legacy_guest_cutovers).where(
                legacy_guest_cutovers.c.actor_hash == hashlib.sha256(actor.encode()).hexdigest()))
        for store in stores:
            store.close()
