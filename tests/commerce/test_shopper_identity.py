"""Durable shopper identity mapping; no client input or real provider implied."""
from concurrent.futures import ThreadPoolExecutor

import pytest

from commerce.shopper_identity import ShopperIdentityStore


@pytest.fixture
def store(tmp_path):
    value = ShopperIdentityStore(f"sqlite:///{tmp_path / 'shoppers.db'}")
    yield value
    value.close()


def test_identity_is_stable_across_restart_and_scoped_to_issuer(store):
    first = store.resolve_verified_subject('firebase', 'project-one', 'user-1')
    assert store.resolve_verified_subject('firebase', 'project-one', 'user-1') == first
    assert store.resolve_verified_subject('firebase', 'project-two', 'user-1') != first
    assert store.resolve_verified_subject('firebase', 'project-one', 'user-2') != first
    reopened = ShopperIdentityStore(store.engine.url)
    try:
        assert reopened.resolve_verified_subject('firebase', 'project-one', 'user-1') == first
    finally:
        reopened.close()


def test_concurrent_first_sign_in_gets_one_identity(store):
    with ThreadPoolExecutor(max_workers=8) as pool:
        ids = list(pool.map(lambda _: store.resolve_verified_subject(
            'firebase', 'project-one', 'user-1'), range(16)))
    assert len(set(ids)) == 1


@pytest.mark.parametrize('provider,issuer,subject', [
    ('', 'project', 'user'), ('firebase', '', 'user'), ('firebase', 'project', ''),
    ('firebase', 'project', ' user '), ('firebase', 'project', 'a' * 129),
    ('firebase', 'project', None), ('unknown', 'project', 'user'),
])
def test_rejects_invalid_provider_identity(store, provider, issuer, subject):
    with pytest.raises(ValueError):
        store.resolve_verified_subject(provider, issuer, subject)


def test_volatile_or_unsupported_storage_rejected():
    with pytest.raises(ValueError):
        ShopperIdentityStore('sqlite:///:memory:')
    with pytest.raises(ValueError):
        ShopperIdentityStore('mysql://localhost/test')
