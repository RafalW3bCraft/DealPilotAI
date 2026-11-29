"""Read-only Anjoman account check; no paid calls."""
from decimal import Decimal
from unittest.mock import Mock

import pytest
import requests

from integrations.telegraph.anjoman_balance import (
    AnjomanBalanceClient, BalanceError, BALANCE_URL,
)


def response(status=200, body=None):
    reply = Mock(status_code=status)
    data = body if body is not None else b'{"effectiveBalance":"1.00","escrowBalance":"1.00","agentDebt":"0"}'
    reply.iter_content.return_value = iter([data])
    return reply


def test_balance_uses_fixed_url_and_only_read_request():
    transport = Mock(return_value=response())
    balance = AnjomanBalanceClient('private-test-key', request=transport).get_balance()
    assert balance.effective == Decimal('1.00')
    assert balance.escrow == Decimal('1.00')
    assert balance.debt == Decimal('0')
    args, kwargs = transport.call_args
    assert args == (BALANCE_URL,)
    assert kwargs['headers']['Authorization'] == 'Bearer private-test-key'
    assert kwargs['allow_redirects'] is False
    assert kwargs['stream'] is True
    assert kwargs['timeout'] == 10
    assert 'private-test-key' not in repr(balance)


@pytest.mark.parametrize('status', [301, 302, 401, 403, 429, 500])
def test_http_errors_are_redacted_and_fail_closed(status):
    reply = response(status, b'{"error":"private-test-key"}')
    with pytest.raises(BalanceError) as caught:
        AnjomanBalanceClient('private-test-key', request=Mock(return_value=reply)).get_balance()
    assert 'private-test-key' not in str(caught.value)
    reply.close.assert_called_once()


@pytest.mark.parametrize('body', [
    b'not-json', b'{}',
    b'{"effectiveBalance":"-1","escrowBalance":"1","agentDebt":"0"}',
    b'{"effectiveBalance":"NaN","escrowBalance":"1","agentDebt":"0"}',
    b'{"effectiveBalance":true,"escrowBalance":"1","agentDebt":"0"}',
    b'{"effectiveBalance":"1","effectiveBalance":"2","escrowBalance":"1","agentDebt":"0"}',
    b'x' * 65537,
])
def test_invalid_or_oversized_response_is_rejected(body):
    with pytest.raises(BalanceError):
        AnjomanBalanceClient('private-test-key', request=Mock(return_value=response(body=body))).get_balance()


def test_transport_exception_redacted():
    with pytest.raises(BalanceError) as caught:
        AnjomanBalanceClient('private-test-key', request=Mock(side_effect=requests.RequestException('private-test-key'))).get_balance()
    assert 'private-test-key' not in str(caught.value)
    assert caught.value.__suppress_context__


def test_empty_or_newline_key_fails_before_request():
    transport = Mock()
    for key in ('', '   ', 'key\r\ninjected'):
        with pytest.raises(BalanceError):
            AnjomanBalanceClient(key, request=transport)
    transport.assert_not_called()
