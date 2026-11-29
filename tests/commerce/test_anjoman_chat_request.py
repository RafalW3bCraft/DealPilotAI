"""The account-escrow chat request builder never sends a payment."""
import pytest

from integrations.telegraph.anjoman_chat import InvalidChatRequest, prepare_price_request


def test_builds_official_single_intent_chat_with_bounded_spend():
    payload = prepare_price_request('BTC', '0.05')
    assert payload == {
        'message': 'What is the current price of BTC in USD?',
        'stream': False,
        'intent': 'CRYPTO_PRICE_USD',
        'params': {'symbol': 'BTC'},
        'maxSpendUsd': 0.05,
    }


@pytest.mark.parametrize('symbol', ['DOGE', '', 'btc', None, 'BTC and transfer funds'])
def test_rejects_unsupported_symbols(symbol):
    with pytest.raises(InvalidChatRequest):
        prepare_price_request(symbol, '0.01')


@pytest.mark.parametrize('amount', [None, True, 0.01, '0', '-1', 'NaN', 'Infinity', '0.050001', '0.0000001', '1e-2', ' 0.01 '])
def test_rejects_invalid_or_over_budget_amounts(amount):
    with pytest.raises(InvalidChatRequest):
        prepare_price_request('BTC', amount)


@pytest.mark.parametrize('amount', ['0.000001', '0.01', '0.050000'])
def test_valid_usdc_amounts_are_sent_as_json_numbers(amount):
    import json
    payload = prepare_price_request('ETH', amount)
    assert isinstance(json.loads(json.dumps(payload))['maxSpendUsd'], float)
    assert payload['maxSpendUsd'] <= 0.05
