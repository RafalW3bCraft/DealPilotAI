from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import pytest
from sqlalchemy import select
from commerce.storage import CommerceStorage, InventoryBalance, InventoryReservation
from commerce.cart_service import CartService
from commerce.catalog import Catalog
from commerce.schemas import CartItem
from commerce.exceptions import CartError
from tests.commerce.test_checkout_service import FakeConfig


def test_last_unit_and_ambiguous_payment_recovery(tmp_path):
    storage=CommerceStorage(f'sqlite:///{tmp_path}/stock.db')
    catalog=Catalog(Path(__file__).resolve().parents[2]/'config/merchant_catalog.json')
    cart=CartService(catalog,storage,FakeConfig())
    quotes=[cart.create_quote(str(i),[CartItem(sku='DP-LAMP-001',quantity=1)]) for i in range(2)]
    def checkout(i):
        try:
            return storage.create_checkout_attempt(storage.get_quote(quotes[i].quote_id).id,str(i),str(i),'ORDER_CREATED',stock_snapshot={'DP-LAMP-001':1})
        except CartError:return None
    with ThreadPoolExecutor(max_workers=2) as pool:results=list(pool.map(checkout,range(2)))
    assert sum(r is not None for r in results)==1
    attempt=next(r for r in results if r)
    storage.set_attempt_status(attempt.id,'REQUIRES_REVIEW',('ORDER_CREATED',))
    with storage.session() as s:
        assert s.get(InventoryBalance,'DP-LAMP-001').available==0
    restarted=CommerceStorage(f'sqlite:///{tmp_path}/stock.db')
    restarted.set_attempt_status(attempt.id,'CANCELED',('REQUIRES_REVIEW',))
    assert not restarted.set_attempt_status(attempt.id,'CANCELED',('REQUIRES_REVIEW',))
    with restarted.session() as s:
        assert s.get(InventoryBalance,'DP-LAMP-001').available==1
        assert s.scalar(select(InventoryReservation)).state=='released'


def test_failed_multi_line_reservation_rolls_back_every_line(tmp_path):
    storage=CommerceStorage(f'sqlite:///{tmp_path}/stock.db')
    catalog=Catalog(Path(__file__).resolve().parents[2]/'config/merchant_catalog.json')
    products=catalog.list_products()[:2]
    quote=CartService(catalog,storage,FakeConfig()).create_quote('buyer',[CartItem(sku=p.sku,quantity=1) for p in products])
    stocks={products[0].sku:1,products[1].sku:0}
    with pytest.raises(CartError):
        storage.create_checkout_attempt(storage.get_quote(quote.quote_id).id,'buyer','key','ORDER_CREATED',stock_snapshot=stocks)
    assert storage.list_orders()==[]
    with storage.session() as s:assert list(s.scalars(select(InventoryReservation)))==[]
