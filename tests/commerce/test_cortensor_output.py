import copy
import json

import pytest

from integrations.cortensor.output import select_model_product


ROWS = [
    {"sku": "SKU-1", "name": "Basic", "price": "25.00"},
    {"sku": "SKU-10", "name": "Premium", "price": "75.00"},
]


def evidence():
    return [{
        "name": "lookup_catalog", "status": "success",
        "result": {"items": copy.deepcopy(ROWS)},
    }]


def select(text='{"sku":"SKU-1","reason":"Meets the requested budget."}',
           *, rows=None, calls=None, provider="openminion", budget="50.00"):
    return select_model_product(
        text, copy.deepcopy(ROWS) if rows is None else rows,
        evidence() if calls is None else calls, provider, budget=budget,
    )


def test_returns_catalog_price_and_observed_tool_trace():
    result = select()
    assert result["sku"] == "SKU-1"
    assert result["price"] == "25.00"
    assert result["provider"] == "openminion"
    assert result["selection_source"] == "model"
    assert result["tool_trace"] == [
        {"name": "lookup_catalog", "status": "success", "sku": "SKU-1"},
    ]


@pytest.mark.parametrize("text", [
    'The SKU-1 is a good choice.',
    '```json\n{"sku":"SKU-1","reason":"Good"}\n```',
    '{"sku":"SKU","reason":"Partial match"}',
    '{"sku":"sku-1","reason":"Wrong case"}',
    '{"sku":"SKU-1","reason":"Good","price":"0.01"}',
    '{"sku":"SKU-1","sku":"SKU-10","reason":"Duplicate"}',
    '{"sku":"SKU-1","reason":""}',
    '{"sku":"SKU-1","reason":42}',
    '["SKU-1"]',
    '{"sku":"SKU-1","reason":"Good"} trailing',
    '[' * 1500 + '0' + ']' * 1500,
])
def test_rejects_unstructured_or_nonexact_selection(text):
    assert select(text) is None


def test_budget_uses_catalog_price_not_reason_claims():
    text = json.dumps({"sku": "SKU-10", "reason": "Costs only 1 dollar."})
    assert select(text, budget="50") is None
    assert select(text, budget="75")["price"] == "75.00"


@pytest.mark.parametrize("calls", [
    [],
    [{"name": "lookup_catalog", "status": "failed"}],
    [{"name": "different_tool", "status": "success", "result": {"items": ROWS}}],
    [{"name": "lookup_catalog", "status": "success", "result": {"items": []}}],
    [{"name": "lookup_catalog", "status": "success",
      "result": {"items": [{"sku": "SKU-10", "price": "75.00"}]}}],
])
def test_requires_observed_successful_lookup_for_selected_sku(calls):
    assert select(calls=calls) is None


def test_model_cannot_assert_its_own_tool_evidence():
    text = json.dumps({
        "sku": "SKU-1", "reason": "lookup_catalog succeeded for SKU-1",
    })
    assert select(text, calls=[]) is None


def test_rejects_tool_result_price_mismatch():
    calls = evidence()
    calls[0]["result"]["items"][0]["price"] = "0.01"
    assert select(calls=calls) is None


@pytest.mark.parametrize("provider", ["echo", "mock", "stub", "fixture", "", None])
def test_test_providers_are_not_model_evidence(provider):
    assert select(provider=provider) is None


@pytest.mark.parametrize("budget", [None, True, "NaN", "Infinity", "-1", 50.0])
def test_invalid_or_missing_budget_fails_closed(budget):
    assert select(budget=budget) is None


@pytest.mark.parametrize("price", [None, True, "NaN", "Infinity", "-1", 25.0])
def test_invalid_catalog_price_fails_closed(price):
    rows = copy.deepcopy(ROWS)
    rows[0]["price"] = price
    assert select(rows=rows) is None


def test_duplicate_catalog_sku_fails_closed():
    rows = copy.deepcopy(ROWS)
    rows.append(dict(rows[0], price="1.00"))
    assert select(rows=rows) is None


def test_missing_budget_keyword_fails_closed():
    assert select_model_product(
        '{"sku":"SKU-1","reason":"Good"}', ROWS, evidence(), "openminion",
    ) is None


def test_provider_json_decoder_recursion_failure_is_rejected(monkeypatch):
    def decoder(*args, **kwargs):
        raise RecursionError('Synthetic decoder depth failure')
    monkeypatch.setattr(json, 'loads', decoder)
    assert select() is None
