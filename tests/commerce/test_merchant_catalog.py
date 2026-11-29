from concurrent.futures import ThreadPoolExecutor
from decimal import Decimal

import pytest

from commerce.merchant_accounts import MerchantAccounts
from commerce.merchant_catalog import CatalogConflict, MerchantCatalog
from commerce.schemas import CatalogProduct

PASSWORD = "correct-horse-battery-123"


def product(**changes):
    data = dict(
        sku="SKU-1", title="Merchant product", description="Product description",
        price="12.50", currency="USD", stock=3, category="Accessories",
        version=1, source="MERCHANT", rights_evidence="Merchant owns inventory",
        active=True,
    )
    data.update(changes)
    return CatalogProduct.model_validate(data)


@pytest.fixture
def setup(tmp_path):
    accounts = MerchantAccounts(f"sqlite:///{tmp_path / 'merchant.sqlite'}")
    owner = accounts.bootstrap_owner("owner@example.com", PASSWORD, "First shop")
    token = accounts.login(owner["email"], PASSWORD, owner["organization_id"])
    catalog = MerchantCatalog(accounts)
    yield accounts, catalog, owner, token
    accounts.close()


def member_token(accounts, owner, owner_token, role):
    email = f"{role}@example.com"
    invitation = accounts.invite(
        owner_token, owner["organization_id"], email, role,
    )
    accounts.accept_invitation(invitation, PASSWORD)
    return accounts.login(email, PASSWORD, owner["organization_id"])


def test_catalog_products_export_and_restart(setup):
    accounts, catalog, _, token = setup
    saved = catalog.upsert(token, [product()])[0]
    assert isinstance(saved, CatalogProduct)
    assert saved.category == "Accessories"
    assert saved.version == 1
    exported = catalog.export(token)
    assert exported[0]["price"] == "12.50"
    reopened = MerchantAccounts(accounts.engine.url)
    try:
        assert MerchantCatalog(reopened).products(token) == [saved]
    finally:
        reopened.close()


@pytest.mark.parametrize('changes', [{'sku': 'bad/path'}, {'sku': 'line\nbreak'},
    {'title': 'x' * 256}, {'description': 'x' * 4001}, {'rights_evidence': 'x' * 2001}])
def test_catalog_write_rejects_unusable_identifiers_and_unbounded_context(setup, changes):
    _, catalog, _, token = setup
    with pytest.raises(ValueError):
        catalog.create(token, product(**changes))
    assert catalog.products(token) == []


def test_same_sku_isolated_between_organizations(setup):
    accounts, catalog, _, first_token = setup
    second = accounts.bootstrap_owner("owner@second.com", PASSWORD, "Second shop")
    second_token = accounts.login(
        second["email"], PASSWORD, second["organization_id"],
    )
    catalog.upsert(first_token, [product(stock=1)])
    catalog.upsert(second_token, [product(stock=9, price="99.00")])
    catalog.adjust_stock(first_token, "SKU-1", -1, "Sold")
    assert catalog.products(first_token)[0].stock == 0
    assert catalog.products(second_token)[0].stock == 9
    assert catalog.products(second_token)[0].price == Decimal("99.00")
    assert len(catalog.stock_events(first_token)) == 2
    assert len(catalog.stock_events(second_token)) == 1


def test_viewer_read_export_only_operator_can_edit(setup):
    accounts, catalog, owner, owner_token = setup
    viewer = member_token(accounts, owner, owner_token, "viewer")
    operator = member_token(accounts, owner, owner_token, "operator")
    catalog.upsert(operator, [product()])
    assert catalog.products(viewer)
    assert catalog.export(viewer)
    assert catalog.stock_events(viewer)
    with pytest.raises(PermissionError):
        catalog.upsert(viewer, [product()])
    with pytest.raises(PermissionError):
        catalog.adjust_stock(viewer, "SKU-1", 1, "Restocked")
    assert catalog.adjust_stock(operator, "SKU-1", 1, "Restocked").stock == 4


def test_catalog_edit_preserves_stock_and_controls_versions(setup):
    _, catalog, _, token = setup
    catalog.upsert(token, [product()])
    adjusted = catalog.adjust_stock(token, "SKU-1", -2, "Sold")
    edited = catalog.upsert(token, [
        product(price="15.00", title="Updated title", stock=100,
                version=adjusted.version),
    ])[0]
    assert edited.stock == 1
    assert edited.price == Decimal("15.00")
    assert edited.title == "Updated title"
    assert edited.version == 3
    with pytest.raises(CatalogConflict):
        catalog.upsert(token, [product()])
    assert catalog.products(token) == [edited]
    assert len(catalog.stock_events(token)) == 2


def test_import_is_atomic_on_stale_existing_product(setup):
    _, catalog, _, token = setup
    catalog.upsert(token, [product()])
    catalog.adjust_stock(token, "SKU-1", 1, "Restocked")
    with pytest.raises(CatalogConflict):
        catalog.upsert(token, [
            product(sku="NEW"), product(version=1),
        ])
    assert [p.sku for p in catalog.products(token)] == ["SKU-1"]
    assert catalog.stock_events(token, sku="NEW") == []


def test_import_rejects_invalid_data_duplicates_and_tenant_fields(setup):
    _, catalog, _, token = setup
    invalid = product(sku="BAD").model_dump(mode="json")
    invalid["stock"] = -1
    with pytest.raises(ValueError):
        catalog.upsert(token, [product(), invalid])
    with pytest.raises(ValueError):
        catalog.upsert(token, [product(), product()])
    injected = product().model_dump(mode="json")
    injected["organization_id"] = "another-organization"
    with pytest.raises(ValueError):
        catalog.upsert(token, [injected])
    with pytest.raises(ValueError):
        catalog.upsert(token, [])
    with pytest.raises(ValueError):
        catalog.upsert(token, [product()] * 501)
    assert catalog.products(token) == []
    assert catalog.stock_events(token) == []


def test_concurrent_last_unit_never_negative(setup):
    _, catalog, _, token = setup
    catalog.upsert(token, [product(stock=1)])

    def sell():
        try:
            catalog.adjust_stock(token, "SKU-1", -1, "Sold")
            return True
        except ValueError:
            return False

    with ThreadPoolExecutor(max_workers=2) as executor:
        outcomes = list(executor.map(lambda _: sell(), range(2)))
    assert sorted(outcomes) == [False, True]
    assert catalog.products(token)[0].stock == 0
    adjustments = [
        event for event in catalog.stock_events(token)
        if event["kind"] == "adjustment"
    ]
    assert len(adjustments) == 1


def test_audit_matches_committed_stock_and_actor(setup):
    _, catalog, owner, token = setup
    catalog.upsert(token, [product(stock=3)])
    catalog.adjust_stock(token, "SKU-1", -1, " Customer purchase ")
    with pytest.raises(ValueError):
        catalog.adjust_stock(token, "SKU-1", -3, "Oversell")
    events = catalog.stock_events(token)
    assert len(events) == 2
    adjustment = next(event for event in events if event["kind"] == "adjustment")
    assert adjustment["actor_user_id"] == owner["user_id"]
    assert adjustment["organization_id"] == owner["organization_id"]
    assert adjustment["stock_before"] == 3
    assert adjustment["stock_after"] == 2
    assert adjustment["delta"] == -1
    assert adjustment["product_version"] == 2
    assert adjustment["reason"] == "Customer purchase"


def test_revoked_session_cannot_read_or_write(setup):
    accounts, catalog, _, token = setup
    catalog.upsert(token, [product()])
    accounts.revoke_session(token)
    for operation in [
        lambda: catalog.products(token),
        lambda: catalog.export(token),
        lambda: catalog.stock_events(token),
        lambda: catalog.upsert(token, [product()]),
        lambda: catalog.adjust_stock(token, "SKU-1", 1, "Restock"),
    ]:
        with pytest.raises(PermissionError):
            operation()


def test_inactive_products_and_adjustment_validation(setup):
    _, catalog, _, token = setup
    catalog.upsert(token, [product(active=False)])
    assert catalog.products(token) == []
    assert len(catalog.export(token)) == 1
    for delta in (True, 0, "1"):
        with pytest.raises(ValueError):
            catalog.adjust_stock(token, "SKU-1", delta, "Restock")
    with pytest.raises(ValueError):
        catalog.adjust_stock(token, "SKU-1", 1, " ")
    with pytest.raises(CatalogConflict):
        catalog.adjust_stock(
            token, "SKU-1", 1, "Restock", expected_version=2,
        )
    with pytest.raises(KeyError):
        catalog.adjust_stock(token, "UNKNOWN", 1, "Restock")
    assert len(catalog.stock_events(token)) == 1


def test_create_never_overwrites_existing_product_and_requires_writer(setup):
    accounts, catalog, owner, token = setup
    viewer = member_token(accounts, owner, token, 'viewer')
    saved = catalog.create(token, product())
    assert saved.stock == 3 and saved.version == 1
    with pytest.raises(CatalogConflict):
        catalog.create(token, product(title='Replacement', stock=8))
    assert catalog.products(token)[0].title == 'Merchant product'
    with pytest.raises(PermissionError):
        catalog.create(viewer, product(sku='VIEWER-1'))
