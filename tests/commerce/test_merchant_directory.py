import pytest

from commerce.merchant_directory import MerchantDirectory
from commerce.merchant_catalog import MerchantCatalog
from tests.commerce.test_merchant_catalog import product


def test_owner_approval_controls_store_visibility_and_publication(tmp_path):
    directory = MerchantDirectory(f'sqlite:///{tmp_path}/platform.db')
    try:
        directory.bootstrap_platform_owner('verified-platform-actor')
        organization = directory.apply('merchant-actor', 'Real Store', 'real-store')
        assert directory.stores() == []
        with pytest.raises(PermissionError):
            directory.decide('merchant-actor', organization, 'approved', 'self approval')
        catalog = MerchantCatalog(directory.catalog_accounts('merchant-actor', organization))
        with pytest.raises(PermissionError):
            catalog.create('merchant-actor', product())
        draft = product(active=False)
        catalog.create('merchant-actor', draft)
        assert directory.published_products('real-store') == []
        directory.decide('verified-platform-actor', organization, 'approved', 'Owner reviewed merchant')
        assert directory.stores()[0]['slug'] == 'real-store'
        catalog.upsert('merchant-actor', [product()])
        assert directory.published_products('real-store')[0].sku == product().sku
        directory.decide('verified-platform-actor', organization, 'suspended', 'Review required')
        assert directory.stores() == []
        assert directory.published_products('real-store') == []
        with pytest.raises(PermissionError):
            catalog.export('merchant-actor')
    finally:
        directory.close()


def test_cross_merchant_access_and_unverified_actor_fields_are_rejected(tmp_path):
    directory = MerchantDirectory(f'sqlite:///{tmp_path}/platform.db')
    try:
        first = directory.apply('actor-one', 'One', 'store-one')
        second = directory.apply('actor-two', 'Two', 'store-two')
        with pytest.raises(PermissionError):
            directory.identity('actor-two', first)
        with pytest.raises(PermissionError):
            directory.identity('actor-one', second)
        with pytest.raises(ValueError):
            directory.apply('actor-one', 'X', '../bad')
        with pytest.raises(ValueError):
            directory.apply('actor-one', 'X', 'store-two')
        assert directory.memberships('actor-one')[0]['organization_id'] == first
    finally:
        directory.close()


def test_explicit_legacy_link_preserves_old_account_and_does_not_approve_store(tmp_path):
    from commerce.merchant_accounts import MerchantAccounts
    url = f'sqlite:///{tmp_path}/platform.db'
    legacy = MerchantAccounts(url)
    owner = legacy.bootstrap_owner('old@example.org', 'long-test-password-123', 'Existing store')
    directory = MerchantDirectory(url)
    try:
        directory.link_legacy_member('verified-actor', owner['user_id'], owner['organization_id'], 'existing-store')
        assert directory.identity('verified-actor', owner['organization_id'])['role'] == 'owner'
        assert directory.stores() == []
        assert legacy.login('old@example.org', 'long-test-password-123', owner['organization_id'])
        with pytest.raises(ValueError):
            directory.link_legacy_member('different-actor', owner['user_id'], owner['organization_id'], 'existing-store')
    finally:
        legacy.close()
        directory.close()
