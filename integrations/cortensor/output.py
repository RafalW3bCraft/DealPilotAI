"""Validate model output against trusted catalog and SDK-recorded tool results."""
import json
from decimal import Decimal, InvalidOperation


def output_format(text):
    """Describe format with fixed labels, never exporting model text/reasoning.

    This is diagnostic only. Wrapped objects remain invalid selections.
    """
    if not isinstance(text, str) or not text.strip():
        return 'empty'
    if len(text) > 8192:
        return 'oversized'
    try:
        decoded = json.loads(text)
        return 'json-object' if isinstance(decoded, dict) else 'other-json'
    except ValueError:
        if '<think>' in text:
            return 'thinking-markup'
        if text.lstrip().startswith('```'):
            return 'fenced-json'
        if '{' in text and '}' in text:
            return 'contains-json'
        return 'non-json'
    except RecursionError:
        return 'complex-json'


def _object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("Duplicate field")
        result[key] = value
    return result


def _money(value):
    if isinstance(value, bool) or not isinstance(value, (str, int, Decimal)):
        raise ValueError("Invalid money")
    amount = Decimal(value)
    if not amount.is_finite() or amount < 0:
        raise ValueError("Invalid money")
    return amount


def select_model_product(text, rows, tool_calls, provider, *, budget=None):
    """tool_calls must come from trusted SDK instrumentation, never model text."""
    if provider not in ("openminion", "cortensor"):
        return None
    if not isinstance(text, str) or len(text) > 8192:
        return None
    if not isinstance(rows, list) or not isinstance(tool_calls, list):
        return None
    try:
        ceiling = _money(budget)
        selected = json.loads(text, object_pairs_hook=_object)
        if not isinstance(selected, dict) or set(selected) != {"sku", "reason"}:
            return None
        sku, reason = selected["sku"], selected["reason"]
        if (not isinstance(sku, str) or not sku
                or not isinstance(reason, str) or not reason.strip()
                or len(reason) > 1000):
            return None
        catalog = {}
        for row in rows:
            if not isinstance(row, dict):
                return None
            row_sku = row.get("sku")
            if not isinstance(row_sku, str) or not row_sku or row_sku in catalog:
                return None
            catalog[row_sku] = row
        if sku not in catalog:
            return None
        price = _money(catalog[sku].get("price"))
        if price > ceiling:
            return None
        observed = False
        for call in tool_calls:
            if (not isinstance(call, dict) or call.get("name") != "lookup_catalog"
                    or call.get("status") != "success"):
                continue
            result = call.get("result")
            items = result.get("items") if isinstance(result, dict) else None
            if not isinstance(items, list):
                continue
            for item in items:
                if isinstance(item, dict) and item.get("sku") == sku:
                    if _money(item.get("price")) != price:
                        return None
                    observed = True
        if not observed:
            return None
        return {
            "sku": sku, "reason": reason.strip(), "price": format(price, "f"),
            "provider": provider, "selection_source": "model",
            "tool_trace": [{"name": "lookup_catalog", "status": "success", "sku": sku}],
        }
    except (ValueError, TypeError, InvalidOperation, OverflowError, RecursionError):
        return None
