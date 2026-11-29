"""Guest order grants are read access only and do not change payment state."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pytest

from commerce.cart_service import CartService
from commerce.catalog import Catalog
from commerce.guest_order_claims import GuestOrderClaims
from commerce.schemas import CartItem
from commerce.storage import CommerceStorage
from tests.commerce.test_cart_service import FakeConfig


@pytest.fixture
def order(tmp_path):
    storage = CommerceStorage(f'sqlite:///{tmp_path}/commerce.db')
    catalog = Catalog(Path(__file__).resolve().parents[2] / 'config/merchant_catalog.json')
    cart = CartService(catalog, storage, FakeConfig())
    quote = cart.create_quote('guest-owner', [CartItem(sku='DP-LAMP-001', quantity=1)])
    row = storage.get_quote(quote.quote_id)
    attempt = storage.create_checkout_attempt(row.id, 'guest-owner', 'claim-test-key', 'ORDER_CREATED')
    return storage, attempt.id


def test_explicit_claim_is_durable_and_never_changes_order_owner_or_state(order):
    storage, attempt_id = order
    claims = GuestOrderClaims(storage.engine)
    assert claims.claim(attempt_id, 'guest-owner', 'shopper-one') is True
    assert claims.claim(attempt_id, 'guest-owner', 'shopper-one') is False
    assert claims.has_access(attempt_id, 'shopper-one') is True
    assert claims.has_access(attempt_id, 'shopper-two') is False
    assert GuestOrderClaims(storage.engine).has_access(attempt_id, 'shopper-one') is True
    attempt = storage.get_attempt(attempt_id)
    assert attempt.buyer_id == 'guest-owner' and attempt.status == 'ORDER_CREATED'


def test_wrong_guest_or_missing_order_does_not_grant_access(order):
    storage, attempt_id = order
    claims = GuestOrderClaims(storage.engine)
    with pytest.raises(PermissionError):
        claims.claim(attempt_id, 'other-guest', 'shopper-one')
    with pytest.raises(PermissionError):
        claims.claim(99999, 'guest-owner', 'shopper-one')
    assert not claims.has_access(attempt_id, 'shopper-one')


def test_competing_claims_have_only_one_winner(order):
    storage, attempt_id = order
    claims = GuestOrderClaims(storage.engine)
    def claim(shopper):
        try:
            return claims.claim(attempt_id, 'guest-owner', shopper)
        except PermissionError:
            return False
    with ThreadPoolExecutor(max_workers=2) as executor:
        results = list(executor.map(claim, ['shopper-one', 'shopper-two']))
    assert results.count(True) == 1
    assert sum(claims.has_access(attempt_id, name) for name in ['shopper-one', 'shopper-two']) == 1


def test_claim_rejects_invalid_ids_and_mismatched_quote_owner(order):
    from sqlalchemy import update
    from commerce.storage import CartQuote
    storage, attempt_id = order
    claims = GuestOrderClaims(storage.engine)
    for args in [(True, 'guest-owner', 'shopper-one'), (attempt_id, '', 'shopper-one'),
                 (attempt_id, 'guest-owner', 'guest-owner')]:
        with pytest.raises(ValueError):
            claims.claim(*args)
    with storage.engine.begin() as connection:
        connection.execute(update(CartQuote).values(actor_id='different-guest'))
    with pytest.raises(PermissionError):
        claims.claim(attempt_id, 'guest-owner', 'shopper-one')
    assert not claims.has_access(attempt_id, 'shopper-one')
