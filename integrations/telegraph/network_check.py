"""Read-only checks for the currently documented Telegraph Sepolia contracts.

This identifies contracts on one RPC, not the network of an API-key account.
It cannot authorize a payment or authenticate a provider receipt.
"""
import re

DIAMOND = '0x72a70e949362670bf8bcead24efc5b8f950aa08b'
TEST_USDC = '0xcc194e1a843b658526d0d5c431f670028582ae17'


class NetworkCheckError(Exception):
    """The expected network or contracts could not be verified."""


def inspect_testnet(rpc):
    try:
        chain = rpc('eth_chainId', [])
        code = rpc('eth_getCode', [DIAMOND, 'latest'])
        token = rpc('eth_call', [{'to': DIAMOND, 'data': '0x11eac855'}, 'latest'])
        if chain != '0xaa36a7':
            raise ValueError('Wrong chain')
        if not isinstance(code, str) or not re.fullmatch(r'0x(?:[0-9a-fA-F]{2})+', code):
            raise ValueError('Invalid contract code')
        if (not isinstance(token, str) or not re.fullmatch(r'0x0{24}[0-9a-fA-F]{40}', token)
                or ('0x' + token[-40:]).lower() != TEST_USDC):
            raise ValueError('Unexpected token')
    except Exception:
        raise NetworkCheckError('Could not verify Telegraph Sepolia contracts') from None
    return {
        'chain_id': 11155111,
        'diamond_address': DIAMOND,
        'token_address': TEST_USDC,
        'account_network_verified': False,
        'payment_authorized': False,
        'trust_note': 'Results depend on the RPC; API account and provider settlement are not verified.',
    }
