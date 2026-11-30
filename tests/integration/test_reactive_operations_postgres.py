"""Local PostgreSQL operating-store acceptance; no chains, models or credits."""
from concurrent.futures import ThreadPoolExecutor

import pytest
from sqlalchemy import text
from sqlalchemy.exc import DBAPIError

from commerce.reactive_operations import ReactiveOperations, migrate_operations
from tests.integration.test_tenant_reservations_postgres import postgres_inventory  # noqa: F401


@pytest.fixture
def operations(postgres_inventory):
    directory, _, _ = postgres_inventory
    migrate_operations(directory.engine)
    now = [2_000_000_000]
    store = ReactiveOperations(directory, clock=lambda: now[0])
    org = directory.memberships('merchant')[0]['organization_id']
    deployment = store.register_deployment('merchant', org, {'policy': 'test', 'chain_ids': [84532, 5318007, 1301]})
    grant = store.issue_grant('merchant', org, deployment['id'], {'sku_versions': {'SKU-1': 1},
        'provider': 'featherless', 'model': 'reviewed-model', 'expires_at': now[0] + 3600, 'max_daily_calls': 2})
    return store, deployment, grant, now


def event(tx='ab'):
    return {'contract': '0x' + '11' * 20, 'tx_hash': '0x' + tx * 32,
        'log_index': 0, 'block_hash': '0x' + '22' * 32, 'block_number': 100}


def discover(store, grant, **kwargs):
    return store.discover(grant['id'], 84532, expected_cursor=100, next_block=110,
        events=[event()], **kwargs)


def test_explicit_migration_and_immutable_deployment(operations):
    store, deployment, _, _ = operations
    migrate_operations(store.engine)
    with pytest.raises(DBAPIError), store.engine.begin() as conn:
        conn.execute(text("UPDATE reactive_operating_deployments SET policy_json='{}'"))
    assert store.get_deployment(deployment['id'])['policy_json'] == deployment['policy_json']


def test_grant_epoch_revokes_old_authority_and_expiry(operations):
    store, deployment, grant, now = operations
    replacement = store.issue_grant('merchant', grant['organization_id'], deployment['id'],
        {'sku_versions': {'SKU-1': 1}, 'provider': 'featherless', 'model': 'reviewed-model',
         'expires_at': now[0] + 50, 'max_daily_calls': 2})
    assert replacement['epoch'] == grant['epoch'] + 1
    with store.engine.begin() as conn:
        with pytest.raises(PermissionError):
            store.assert_authority(conn, grant['id'])
        store.assert_authority(conn, replacement['id'], phase='publish')
    now[0] += 50
    with store.engine.begin() as conn, pytest.raises(PermissionError):
        store.assert_authority(conn, replacement['id'])


def test_atomic_cursor_duplicate_and_stable_reorg_identity(operations):
    store, _, grant, _ = operations
    first = discover(store, grant)
    changed = event()
    changed['block_hash'] = '0x' + '33' * 32
    assert store.logical_event_key(84532, event()) == store.logical_event_key(84532, changed)
    with pytest.raises(ValueError, match='cursor'):
        discover(store, grant)
    assert len(first) == 1 and store.cursor(grant['id'], 84532) == 110
    assert len(store.discover(grant['id'], 84532, expected_cursor=110, next_block=120,
        events=[dict(changed, block_number=115)])) == 1
    assert len(store.queue(grant['id'])) == 1


def test_invalid_event_rolls_back_cursor(operations):
    store, _, grant, _ = operations
    with pytest.raises(ValueError):
        store.discover(grant['id'], 84532, expected_cursor=100, next_block=110,
            events=[event(), dict(event('cd'), log_index=-1)])
    assert store.cursor(grant['id'], 84532) is None and store.queue(grant['id']) == []


def test_discovery_lease_reclaim_never_reclaims_claimed_model(operations):
    store, _, grant, now = operations
    discover(store, grant)
    first = store.lease(grant['id'])
    assert store.lease(grant['id']) is None
    now[0] += 61
    second = store.lease(grant['id'])
    assert second['lease_token'] != first['lease_token']
    with pytest.raises(PermissionError):
        store.claim_inference(grant['id'], first['id'], first['lease_token'])
    store.claim_inference(grant['id'], second['id'], second['lease_token'])
    now[0] += 86400
    assert store.lease(grant['id']) is None  # No paid CLAIMED job ever becomes discoverable.


def test_concurrent_discovery_and_lease_have_one_winner(operations):
    store, _, grant, _ = operations
    def scan(_):
        try:
            return discover(store, grant)
        except ValueError:
            return None
    with ThreadPoolExecutor(max_workers=2) as pool:
        assert sum(result is not None for result in pool.map(scan, range(2))) == 1
    with ThreadPoolExecutor(max_workers=2) as pool:
        assert sum(result is not None for result in pool.map(lambda _: store.lease(grant['id']), range(2))) == 1


def test_observations_and_reconciliation_append_only(operations):
    store, _, grant, _ = operations
    row = discover(store, grant)[0]
    store.append_observation(grant['id'], row['id'], 'INVALIDATED', {'reason': 'reorg'})
    store.reconcile(grant['id'], row['id'], 'manual-review', {'checked': True})
    for table in ('reactive_operating_observations', 'reactive_operating_reconciliations'):
        with pytest.raises(DBAPIError), store.engine.begin() as conn:
            conn.execute(text('DELETE FROM ' + table))
    assert store.queue(grant['id'])[0]['state'] == 'DISCOVERED'


def test_live_membership_and_catalog_version_are_rechecked(operations):
    store, _, grant, _ = operations
    with store.engine.begin() as conn:
        conn.execute(text("UPDATE tenant_catalog_products SET version=version+1"))
    with store.engine.begin() as conn, pytest.raises(PermissionError):
        store.assert_authority(conn, grant['id'], phase='publish')
