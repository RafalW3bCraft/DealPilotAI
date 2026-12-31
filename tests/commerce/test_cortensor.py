"""Procurement advice stays on catalog prices, with or without OpenMinion."""

from decimal import Decimal
from types import SimpleNamespace

import pytest

from integrations.cortensor.advisor import ProcurementAdvisor


def _product(sku, title, price):
    return SimpleNamespace(
        sku=sku,
        title=title,
        description=title,
        price=Decimal(price),
        currency="USD",
        stock=4,
        category="audio",
        active=True,
    )


class Catalog:
    def __init__(self, products):
        self.products = products

    def search_products(self, query, category=None, budget_max=None, limit=8):
        found = []
        for product in self.products:
            if budget_max is not None and product.price > budget_max:
                continue
            haystack = f"{product.title} {product.sku}".lower()
            if query and query.lower() not in haystack:
                continue
            found.append(product)
        return found[:limit]

    def get_product(self, sku):
        return next((product for product in self.products if product.sku == sku), None)


def _catalog():
    return Catalog(
        [
            _product("HP-1", "Studio headphones", "40.00"),
            _product("HP-2", "Travel headphones", "25.00"),
        ]
    )


def test_deterministic_advice_copies_catalog_price():
    advice = ProcurementAdvisor(_catalog()).advise("headphones", budget="30")
    assert advice["selected"]["sku"] == "HP-2"
    assert advice["selected"]["price"] == "25.00"
    assert advice["quote"]["total"] == "25.00"
    assert advice["model_backed"] is False


def test_echo_provider_cannot_choose_a_product():
    def echo(query, rows):
        return "openminion: " + rows[0]["sku"]

    advice = ProcurementAdvisor(_catalog(), runner=echo, provider="echo").advise("headphones")
    assert advice["model_backed"] is False
    assert advice["selected"]["price"] == "25.00"


def test_model_choice_must_be_a_catalog_sku_and_keeps_catalog_price():
    def choose(_query, _rows):
        return {"text":'{"sku":"HP-1","reason":"Meets the request"}',"tool_calls":[{"name":"lookup_catalog","status":"success","result":{"items":_rows}}]}

    advice = ProcurementAdvisor(_catalog(), runner=choose, provider="openai").advise("headphones")
    assert advice["model_backed"] is True
    assert advice["selected"]["sku"] == "HP-1"
    assert advice["selected"]["price"] == "40.00"
    assert advice["quote"]["total"] == "40.00"


def test_invented_sku_falls_back_to_catalog_ranking():
    advice = ProcurementAdvisor(
        _catalog(),
        runner=lambda _query, _rows: "Buy SKU-DOES-NOT-EXIST for $9",
        provider="openai",
    ).advise("headphones")
    assert advice["model_backed"] is False
    assert advice["selected"]["sku"] == "HP-2"
    assert advice["selected"]["price"] == "25.00"


@pytest.mark.parametrize('change', ['price_over_budget', 'price_within_budget', 'currency', 'unavailable', 'rename', 'version'])
def test_catalog_changed_during_inference_requires_a_fresh_selection(change):
    catalog = _catalog()
    catalog.get_product('HP-2').version = 1

    def choose(_query, rows):
        selected = catalog.get_product('HP-2')
        if change.startswith('price'):
            selected.price = Decimal('100' if change == 'price_over_budget' else '27')
        elif change == 'currency':
            selected.currency = 'EUR'
        elif change == 'rename':
            selected.title = 'Replacement charger'
        elif change == 'version':
            selected.version += 1
        else:
            selected.stock = 0
        return {'text': '{"sku":"HP-2","reason":"Within budget"}', 'tool_calls': [
            {'name': 'lookup_catalog', 'status': 'success', 'result': {'items': rows}}]}

    advice = ProcurementAdvisor(catalog, runner=choose, provider='openai').advise('headphones', '30')
    assert advice['selected'] is None
    assert advice['quote'] is None
    assert advice['products'] == []
    assert advice['model_backed'] is False
    assert advice['runtime_note'] == 'Catalog changed. Request a fresh recommendation.'


@pytest.mark.parametrize('budget', ['NaN', 'Infinity', '-1', True, 30.5])
def test_invalid_budget_is_rejected_before_catalog_or_model(budget):
    def forbidden(*args):
        pytest.fail('Invalid input reached the model')
    with pytest.raises(ValueError):
        ProcurementAdvisor(_catalog(), runner=forbidden, provider='openai').advise('headphones', budget)


@pytest.mark.parametrize('query', ['', ' ' * 2, 'x' * 1001, None])
def test_invalid_query_is_rejected_before_model(query):
    with pytest.raises(ValueError):
        ProcurementAdvisor(_catalog()).advise(query)


@pytest.mark.parametrize('prefix', ['', 'openminion: '])
@pytest.mark.parametrize('state,status,termination,accepted', [
    ('completed', 'final_answer', 'final_answer', True),
    ('completed', 'incomplete', 'tool_loop_max_steps', False),
    ('completed', 'blocked', 'final_answer', False),
    ('failed', 'final_answer', 'provider_error', False),
    ('completed', 'final_answer', 'cancelled', False),
    ('completed', 'final_answer', 'canceled', False),
    ('completed', 'final_answer', 'tool_no_success', False),
    ('completed', 'final_answer', 'model_final', True),
    ('completed', 'final_answer', None, True),
    (None, 'final_answer', 'final_answer', False),
    ('completed', None, 'unknown', False),
])
def test_openminion_tool_is_read_only_and_runtime_is_closed(monkeypatch, prefix, state, status, termination, accepted):
    import sys
    from integrations.cortensor.advisor import OpenMinionRunner
    observed = {}
    def tool(**options):
        observed['tool_policy'] = options
        return lambda fn: fn
    class Agent:
        def __init__(self, **options):
            observed['agent'] = options
        def __enter__(self):
            return self
        def __exit__(self, *args):
            observed['closed'] = True
        def run(self, query, **options):
            observed['run'] = options
            observed['agent']['tools'][0]('headphones')
            return SimpleNamespace(text=prefix + '{"sku":"HP-2","reason":"Within budget"}',
                run_state=state, metadata={'adaptive.finalization_status': {'status': status},
                    **({'tool_loop_termination_reason': termination} if termination is not None else {})})
    monkeypatch.setitem(sys.modules, 'openminion', SimpleNamespace(Agent=Agent, tool=tool))
    rows = [{'sku': 'HP-2', 'price': '25.00'}]
    result = OpenMinionRunner('/isolated/config.json', non_thinking=True)('headphones', rows)
    assert observed['tool_policy'] == {'min_scope': 'READ_ONLY', 'idempotent': True}
    assert observed['agent']['forced_tools'] == ['lookup_catalog']
    assert observed['agent']['instructions'].endswith('/no_think')
    assert observed['run']['timeout_seconds'] == 45
    assert observed['closed'] is True
    assert result['tool_calls'][0]['result']['items'] == rows
    assert result['text'] == ('{"sku":"HP-2","reason":"Within budget"}' if accepted else '')
