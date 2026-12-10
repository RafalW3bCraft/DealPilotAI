"""Service presentation/profile boundaries, without real accounts or inference."""
from types import SimpleNamespace

from commerce.reactive_sample import sample_products
from web.views import product_card
from tests.commerce.test_platform_routes import platform  # noqa:F401


def test_service_card_does_not_invent_physical_stock_or_paypal_checkout():
    item, = sample_products('source-kit')
    card = product_card(item)
    assert card['offering_type'] == 'service' and card['stock'] == 0
    assert card['available'] is True and 'PayPal' not in card['lane']
    assert card['service_scope'] == item.service_scope
    assert 'rights_evidence' not in card


def test_read_only_reactive_storefront_explains_actual_ai_workflow(monkeypatch, platform):
    from config import Config
    monkeypatch.setattr(Config, 'REACTIVE_SAMPLE_PROFILE', True, raising=False)
    app, _ = platform
    item, = sample_products('source-kit')
    app.extensions['dealpilot']['catalog'] = SimpleNamespace(list_products=lambda:[item])
    page = app.test_client().get('/shop').text
    assert 'Isolated Reactive evaluation' in page
    assert 'Event-driven AI' in page and 'href="/workspace/reactive"' in page
    assert 'Evaluation service' in page and 'No orders or payments' in page
    assert 'Currently unavailable' not in page
    assert 'id="dp-ai-form"' not in page and 'id="dp-popup-form"' not in page
    assert 'name="sel"' not in page
    assert 'Demo mode · PayPal sandbox' not in page


def test_service_availability_respects_closure_and_goods_keep_stock_rules():
    service, = sample_products('source-kit')
    closed = service.model_copy(update={'accepting_orders':False})
    physical, *_ = sample_products()
    sold_out = physical.model_copy(update={'stock':0})
    assert product_card(closed)['available'] is False
    assert product_card(sold_out)['available'] is False
    assert product_card(physical)['available'] is True
