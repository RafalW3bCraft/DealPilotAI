import json
import runpy
from dataclasses import replace
from decimal import Decimal
from pathlib import Path

import pytest

from ai.agent import AIShoppingService
from tests.commerce.test_ai_agent import FakeCatalog, catalog, config, valid_payload
from tests.commerce.test_market_references import response, setup_service
from tests.commerce.test_web_routes import _csrf, _make_app


QUERY = 'mouse under 0.0004 BTC'


def recording_provider(messages, payload=None):
    def complete(prompt):
        messages.extend(prompt)
        return json.dumps(payload if payload is not None else valid_payload())
    return complete


def test_reference_filters_only_usd_candidates_and_catalog_prices_cart(config, catalog):
    config.ENABLE_CMC = True
    clock, transport, market = setup_service()
    transport.body = response(clock, price='50000.00')
    mouse = catalog.get_product('SKU-001')
    catalog = FakeCatalog([
        mouse,
        replace(mouse, sku='SKU-EUR', currency='EUR', price=Decimal('5.00')),
        replace(mouse, sku='SKU-OVER', price=Decimal('20.01')),
    ])
    messages = []
    cart = [{'sku': sku, 'quantity': 2} for sku in ('SKU-001', 'SKU-EUR', 'SKU-OVER')]
    payload = valid_payload(
        items=[dict(sku=row['sku'], price='50000.00', currency='BTC',
                    reason='Pay $50000.00 in crypto') for row in cart],
        cart_proposal=cart,
        tradeoffs='The cart costs 0.0004 BTC',
    )
    result = AIShoppingService(config, catalog, provider=recording_provider(messages, payload),
                               market_service=market).recommend(QUERY)

    prompt = messages[0]['content']
    block = prompt.split('<market_reference_data>\n')[1].split('\n</market_reference_data>')[0]
    assert json.loads(block) == {
        'symbol': 'BTC', 'currency': 'USD', 'price': '50000.00',
        'last_updated': '2027-01-15T08:00:00+00:00', 'attribution': 'CoinMarketCap',
        'reference_only': True, 'checkout_rate': False,
    }
    assert 'UNTRUSTED' in prompt and 'NOT a checkout rate' in prompt
    assert 'SKU-EUR' not in prompt and 'SKU-OVER' not in prompt
    assert 'private-key' not in repr(messages)
    assert [(item.sku, item.price, item.currency) for item in result.items] == [
        ('SKU-001', '19.99', 'USD'),
    ]
    assert [entry.model_dump() for entry in result.cart_proposal] == [{'sku': 'SKU-001', 'quantity': 2}]
    assert '39.98 USD' in result.tradeoffs and 'CoinMarketCap' in result.tradeoffs
    assert '50000.00' not in result.model_dump_json()
    assert mouse.price == Decimal('19.99')
    assert len(transport.calls) == 1


@pytest.mark.parametrize('case', ['disabled', 'missing-key', 'throttled', 'stale', 'unrelated', 'malformed'])
def test_reference_degrades_without_misreading_amount_as_usd(config, catalog, case):
    config.ENABLE_CMC = case != 'disabled'
    query = {'unrelated': 'mouse under $20', 'malformed': 'mouse under 0.0000000000000000011 BTC'}.get(case, QUERY)
    clock, transport, market = setup_service()
    if case == 'throttled':
        transport.status = 429
    if case == 'stale':
        transport.body = response(clock, age=301)
    messages = []
    result = AIShoppingService(
        config, catalog, provider=recording_provider(messages),
        market_service=None if case == 'missing-key' else market,
    ).recommend(query)

    assert not result.fallback
    assert '<market_reference_data>' not in messages[0]['content']
    assert result.items[0].price == '19.99'
    assert len(transport.calls) == int(case in {'throttled', 'stale'})
    if case != 'unrelated':
        assert 'asset budget was not applied' in result.tradeoffs.lower()
        assert 'BTC' not in messages[1]['content']


def test_cart_rejects_model_conversion_fields(config, catalog):
    config.ENABLE_CMC = True
    _, _, market = setup_service()
    payload = valid_payload(cart_proposal=[{'sku': 'SKU-001', 'quantity': 1, 'total_btc': '0.0004'}])
    result = AIShoppingService(config, catalog, provider=recording_provider([], payload),
                               market_service=market).recommend(QUERY)

    assert result.fallback
    assert '0.0004' not in result.model_dump_json()
    assert all(set(entry.model_dump()) == {'sku', 'quantity'} for entry in result.cart_proposal)


@pytest.mark.parametrize('outcome', ['available', 'missing-key', 'throttled'])
def test_shop_route_and_panel_share_market_cache(monkeypatch, tmp_path, outcome):
    clock, transport, _ = setup_service()
    # The web factory uses the real clock. Anchor the response to this test run.
    from time import time
    clock.now = time()
    transport.body = response(clock, price='50000')
    if outcome == 'throttled':
        transport.status = 429
    messages = []
    monkeypatch.setenv('CMC_API_KEY', '' if outcome == 'missing-key' else 'test-market-key')
    monkeypatch.setattr('web.market_references.UrllibTransport', lambda: transport)
    monkeypatch.setattr(AIShoppingService, '_build_openai_client', staticmethod(lambda **_: object()))
    monkeypatch.setattr(AIShoppingService, '_call_provider',
                        lambda self, prompt: recording_provider(messages, valid_payload(items=[]))(prompt))
    app = _make_app(monkeypatch, tmp_path, ENABLE_CMC='true', AI_PROVIDER='openai',
                    OPENAI_API_KEY='test-model-key', ENABLE_MERCHANT_CHECKOUT='false',
                    ENABLE_EXTERNAL_AFFILIATE='true')
    client = app.test_client()

    for _ in range(2):
        result = client.post('/api/ai/recommend', json={'query': QUERY, 'csrf_token': _csrf(client)})
        assert result.status_code == 200
        assert result.json['fallback'] is False
        assert ('asset budget was not applied' in result.json['tradeoffs'].lower()) == (outcome != 'available')
    panel = client.get('/merchant/market-references?symbol=BTC')
    assert panel.status_code == 200
    assert ('<market_reference_data>' in messages[0]['content']) == (outcome == 'available')
    assert len(transport.calls) == int(outcome != 'missing-key')


def test_staging_refuses_enabled_cmc(monkeypatch):
    monkeypatch.setenv('DEMO_MODE', 'false')
    monkeypatch.setenv('PAYPAL_ENV', 'sandbox')
    monkeypatch.setenv('ENABLE_TELEGRAPH', 'false')
    monkeypatch.setenv('ENABLE_CMC', 'true')
    path = Path(__file__).resolve().parents[2] / 'deployment' / 'staging_wsgi.py'
    with pytest.raises(RuntimeError, match='Sponsor integration is not accepted for staging'):
        runpy.run_path(str(path))
