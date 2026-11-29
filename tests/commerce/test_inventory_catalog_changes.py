"""Inventory must remain bounded by current stock when the catalog changes."""

from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pytest

from commerce.cart_service import CartService
from commerce.catalog import Catalog
from commerce.checkout_service import CheckoutService
from commerce.exceptions import CartError
from commerce.schemas import CartItem
from commerce.storage import CommerceStorage
from tests.commerce.test_checkout_service import FakeConfig, FakeGateway

SKU = "DP-LAMP-001"


class UpdatedCatalog:
    """A catalog whose authoritative stock can change between checkouts."""

    def __init__(self, stock):
        path = Path(__file__).resolve().parents[2] / "config/merchant_catalog.json"
        self.product = Catalog(path).get_product(SKU).model_copy(update={"stock": stock})

    def get_product(self, sku):
        return self.product if sku == SKU else None

    def set_stock(self, stock):
        self.product = self.product.model_copy(update={"stock": stock})


@pytest.fixture
def services(tmp_path):
    storage = CommerceStorage(f"sqlite:///{tmp_path}/inventory.db")
    catalog = UpdatedCatalog(5)
    cart = CartService(catalog, storage, FakeConfig())
    gateway = FakeGateway()
    checkout = CheckoutService(storage, cart, gateway, FakeConfig())
    return storage, catalog, cart, gateway, checkout


def _quote(cart, actor):
    return cart.create_quote(actor, [CartItem(sku=SKU, quantity=1)])


def test_stock_reduction_does_not_allow_sales_beyond_current_on_hand(services):
    storage, catalog, cart, gateway, checkout = services
    first = _quote(cart, "buyer-one")
    checkout.start_checkout("buyer-one", first.quote_id, "buyer-one")

    # One unit remains on hand, already held by the first checkout.
    catalog.set_stock(1)
    second = _quote(cart, "buyer-two")
    with pytest.raises(CartError):
        checkout.start_checkout("buyer-two", second.quote_id, "buyer-two")
    assert len(gateway.create_calls) == 1
    assert len(storage.list_orders()) == 1


def test_restock_makes_new_units_available_without_releasing_existing_hold(services):
    storage, catalog, cart, gateway, checkout = services
    catalog.set_stock(1)
    first = _quote(cart, "buyer-one")
    checkout.start_checkout("buyer-one", first.quote_id, "buyer-one")

    # The original unit remains held; one additional unit is now on hand.
    catalog.set_stock(2)
    # A caller must reconcile the changed catalog through the internal audited boundary.
    storage.reconcile_inventory(SKU, 1, 2, actor_id="system:test")
    second = _quote(cart, "buyer-two")
    checkout.start_checkout("buyer-two", second.quote_id, "buyer-two")
    assert len(gateway.create_calls) == 2
    third = _quote(cart, "buyer-three")
    with pytest.raises(CartError):
        checkout.start_checkout("buyer-three", third.quote_id, "buyer-three")


def test_last_unit_stays_held_during_ambiguous_payment(services):
    storage, catalog, cart, _, _ = services
    catalog.set_stock(1)
    quotes = [_quote(cart, actor) for actor in ("buyer-one", "buyer-two")]

    def reserve(index):
        quote = quotes[index]
        try:
            return storage.create_checkout_attempt(
                storage.get_quote(quote.quote_id).id,
                quote.actor_id,
                quote.actor_id,
                "ORDER_CREATED",
                stock_snapshot={SKU: 1},
            )
        except CartError:
            return None

    with ThreadPoolExecutor(max_workers=2) as pool:
        results = list(pool.map(reserve, range(2)))
    winners = [attempt for attempt in results if attempt is not None]
    assert len(winners) == 1
    storage.set_attempt_status(winners[0].id, "REQUIRES_REVIEW", ("ORDER_CREATED",))
    assert reserve(1 if results[0] else 0) is None


def test_inventory_reconciliation_rejects_stale_or_underallocated_baseline(services):
    storage, catalog, cart, _, checkout = services
    catalog.set_stock(1)
    first = _quote(cart, 'buyer-one')
    checkout.start_checkout('buyer-one', first.quote_id, 'buyer-one')
    with pytest.raises(CartError):
        storage.reconcile_inventory(SKU, 0, 4, actor_id='system:test')
    with pytest.raises(CartError):
        storage.reconcile_inventory(SKU, 1, 0, actor_id='system:test')
    assert storage.get_attempt(request_id=checkout._request_id(first.quote_id, 'buyer-one')).status == 'AWAITING_BUYER_APPROVAL'
