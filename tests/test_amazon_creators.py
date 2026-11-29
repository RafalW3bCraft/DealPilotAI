"""Official request/response contracts with HTTP doubles, not live Amazon data."""
from copy import deepcopy
from datetime import UTC, datetime
from decimal import Decimal

import httpx
import pytest

from integrations.amazon.creators import AmazonCreators, AmazonUnavailable, parse_offer


def item():
    return {'asin': 'B000TEST01', 'detailPageURL': 'https://www.amazon.com/dp/B000TEST01?tag=fixture-20',
            'itemInfo': {'title': {'displayValue': 'Fixture desk lamp'}},
            'offersV2': {'listings': [{'availability': {'type': 'IN_STOCK'},
                'price': {'money': {'amount': Decimal('29.95'), 'currency': 'USD'}}, 'violatesMAP': False,
                'dealDetails': {'accessType': 'ALL', 'endTime': '2026-11-27T13:00:00Z'}}]}}


def test_auth_search_contract_and_cached_token():
    requests = []
    def handler(request):
        import json
        requests.append(request)
        assert request.headers['user-agent'] == 'Agent/DealPilotAI'
        data = json.loads(request.content)
        if request.url.host == 'api.amazon.com':
            assert data == {'grant_type': 'client_credentials', 'client_id': 'fixture-id',
                            'client_secret': 'fixture-secret', 'scope': 'creatorsapi::default'}
            return httpx.Response(200, json={'access_token': 'fixture-token', 'token_type': 'bearer', 'expires_in': 3600})
        assert request.url == 'https://creatorsapi.amazon/catalog/v1/searchItems'
        assert request.headers['authorization'] == 'Bearer fixture-token'
        assert request.headers['x-marketplace'] == 'www.amazon.com'
        assert data['partnerTag'] == 'fixture-20' and data['keywords'] == 'desk lamp'
        assert 'offersV2.listings.dealDetails' in data['resources']
        return httpx.Response(200, json={'searchResult': {'items': []}})
    with httpx.Client(transport=httpx.MockTransport(handler)) as http:
        client = AmazonCreators('fixture-id', 'fixture-secret', '3.1', 'fixture-20', http=http)
        assert client.search('desk lamp') == []
        assert client.search('desk lamp') == []
    assert len(requests) == 3


def test_offer_uses_provider_price_and_earlier_expiry():
    now = int(datetime(2026, 11, 27, 12, tzinfo=UTC).timestamp())
    result = parse_offer(item(), now=now, marketplace='www.amazon.com', partner_tag='fixture-20')
    assert result['price'] == '29.95'
    assert result['expires_at'] == now + 3600
    assert result['source'] == 'AMAZON_AFFILIATE'
    assert 'stock' not in result and 'sku' not in result
    data = item(); data['offersV2']['listings'][0].pop('dealDetails')
    assert parse_offer(data, now=now, marketplace='www.amazon.com', partner_tag='fixture-20')['expires_at'] == now + 18000


@pytest.mark.parametrize('change', [
    lambda x: x.update(detailPageURL='https://amazon.com.evil.example/dp/B000TEST01?tag=fixture-20'),
    lambda x: x.update(detailPageURL='https://www.amazon.com/dp/B000OTHER1?tag=fixture-20'),
    lambda x: x.update(detailPageURL='https://www.amazon.com/dp/B000TEST01?tag=other-20'),
    lambda x: x.update(detailPageURL='https://www.amazon.com/dp/B000TEST01?tag=fixture-20&tag=other-20'),
    lambda x: x['offersV2']['listings'][0]['price']['money'].update(amount='NaN'),
    lambda x: x['offersV2']['listings'][0]['price']['money'].update(amount=True),
    lambda x: x['offersV2']['listings'][0]['availability'].update(type='OUTOFSTOCK'),
    lambda x: x['offersV2']['listings'][0]['dealDetails'].update(endTime='2026-11-27T11:00:00Z'),
    lambda x: x['offersV2']['listings'][0]['dealDetails'].update(startTime='2026-11-28T11:00:00Z'),
    lambda x: x['offersV2']['listings'][0]['dealDetails'].update(endTime='bad timestamp'),
    lambda x: x['offersV2']['listings'][0].update(violatesMAP=True),
    lambda x: x['offersV2']['listings'][0].update(type='SUBSCRIBEAND_SAVE'),
    lambda x: x['offersV2']['listings'][0].update(type='UNKNOWN_OPTION'),
    lambda x: x['offersV2']['listings'][0]['dealDetails'].update(accessType='PRIME_EXCLUSIVE'),
    lambda x: x['offersV2']['listings'][0]['dealDetails'].update(accessType='PRIME_EARLY_ACCESS'),
    lambda x: x['offersV2']['listings'][0]['dealDetails'].pop('accessType'),
    lambda x: x['offersV2']['listings'].append(deepcopy(x['offersV2']['listings'][0])),
])
def test_invalid_offer_cannot_be_published(change):
    data = item(); change(data)
    with pytest.raises(ValueError):
        parse_offer(data, now=1795780800, marketplace='www.amazon.com', partner_tag='fixture-20')


def test_credentials_version_and_marketplace_fail_closed():
    for credentials in [('', 'secret', '3.1', 'fixture-20'), ('id', 'secret', '9.9', 'fixture-20')]:
        with pytest.raises(ValueError):
            AmazonCreators(*credentials)
    with pytest.raises(ValueError):
        AmazonCreators('id', 'secret', '3.1', 'fixture-20', marketplace='evil.example')


def test_provider_failure_does_not_echo_credentials():
    with httpx.Client(transport=httpx.MockTransport(lambda r: httpx.Response(403, text='private-provider-response'))) as http:
        client = AmazonCreators('fixture-id', 'fixture-secret', '3.1', 'fixture-20', http=http)
        with pytest.raises(AmazonUnavailable, match='AUTH_UNAVAILABLE') as error:
            client.search('desk lamp')
        assert 'private-provider-response' not in str(error.value)
