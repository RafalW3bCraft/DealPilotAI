"""Bounded Creators API client using Amazon's documented OAuth/search flow.

References: https://affiliate-program.amazon.com/creatorsapi/docs/en-us/get-started/using-curl
and /api-reference/operations/search-items, /api-reference/resources/offersV2.
No HTML scraping, redirects, dynamic token hosts or raw provider error logging.
"""
from datetime import datetime
from decimal import Decimal, InvalidOperation
import json
import re
from time import time
from urllib.parse import parse_qs, urlsplit

import httpx

TOKEN_ENDPOINTS = {
    '3.1': 'https://api.amazon.com/auth/o2/token',
    '3.2': 'https://api.amazon.co.uk/auth/o2/token',
    '3.3': 'https://api.amazon.co.jp/auth/o2/token',
}
MARKETPLACES = {'www.amazon.com': 'USD', 'www.amazon.co.uk': 'GBP', 'www.amazon.de': 'EUR',
    'www.amazon.fr': 'EUR', 'www.amazon.ca': 'CAD', 'www.amazon.co.jp': 'JPY',
    'www.amazon.com.au': 'AUD', 'www.amazon.in': 'INR'}
REFRESH_SECONDS = 5 * 3600
MAX_RESPONSE_BYTES = 40 * 1024


class AmazonUnavailable(RuntimeError):
    """Safe diagnostic label; does not include upstream payloads or secrets."""


def _timestamp(value):
    if not isinstance(value, str):
        raise ValueError('Invalid provider time')
    parsed = datetime.fromisoformat(value.replace('Z', '+00:00'))
    if parsed.tzinfo is None:
        raise ValueError('Provider timezone required')
    return int(parsed.timestamp())


def parse_offer(item, *, now, marketplace, partner_tag):
    """Require one independently supplied, available offer; never invent stock.

    A five-hour freshness cap hides an offer even when no deal end is published.
    Unknown, ambiguous, malformed, future, MAP-restricted and expired items fail closed.
    """
    try:
        asin = item['asin']
        title = item['itemInfo']['title']['displayValue']
        url = item['detailPageURL']
        if (not isinstance(asin, str) or not re.fullmatch(r'[A-Z0-9]{10}', asin)
                or not isinstance(title, str) or not 1 <= len(title.strip()) <= 500
                or not isinstance(url, str) or len(url) > 2048):
            raise ValueError('Invalid product')
        parsed = urlsplit(url)
        if (parsed.scheme != 'https' or parsed.hostname != marketplace or parsed.port not in (None, 443)
                or parsed.username or parsed.password or parsed.fragment
                or parsed.path != '/dp/' + asin
                or parse_qs(parsed.query).get('tag') != [partner_tag]):
            raise ValueError('Invalid referral URL')
        listings = item['offersV2']['listings']
        if not isinstance(listings, list) or len(listings) != 1:
            raise ValueError('Ambiguous offer')
        listing = listings[0]
        if (listing['availability']['type'] not in {'IN_STOCK', 'INSTOCK', 'INSTOCKSCARCE'}
                or listing.get('violatesMAP') is not False):
            # Explicit false avoids publishing price when the field was not returned.
            raise ValueError('Unavailable price')
        offer_type = listing.get('type')
        if offer_type not in (None, 'LIGHTNINGDEAL', 'LIGHTNING_DEAL'):
            raise ValueError('Restricted or unknown purchase option')
        if offer_type is not None and not isinstance(listing.get('dealDetails'), dict):
            raise ValueError('Lightning deal eligibility required')
        money = listing['price']['money']
        if isinstance(money['amount'], bool):
            raise ValueError('Invalid price')
        amount = Decimal(str(money['amount']))
        currency = money['currency']
        if (not amount.is_finite() or not 0 < amount < Decimal('100000000')
                or currency != MARKETPLACES[marketplace]):
            raise ValueError('Invalid price')
        scale = Decimal('1') if currency == 'JPY' else Decimal('.01')
        if amount != amount.quantize(scale):
            raise ValueError('Invalid price precision')
        expiry = now + REFRESH_SECONDS
        deal = listing.get('dealDetails')
        if deal is not None:
            if not isinstance(deal, dict) or deal.get('accessType') != 'ALL':
                raise ValueError('Restricted or unknown deal eligibility')
            if deal.get('startTime') is not None and _timestamp(deal['startTime']) > now:
                raise ValueError('Future deal')
            if deal.get('endTime') is not None:
                expiry = min(expiry, _timestamp(deal['endTime']))
        if expiry <= now:
            raise ValueError('Expired offer')
        return dict(asin=asin, title=title.strip(), url=url, price=str(amount.quantize(scale)),
                    currency=currency, checked_at=now, expires_at=expiry, source='AMAZON_AFFILIATE')
    except (KeyError, TypeError, IndexError, InvalidOperation, OverflowError) as exc:
        raise ValueError('Invalid provider offer') from exc


class AmazonCreators:
    def __init__(self, credential_id, credential_secret, version, partner_tag, *,
                 marketplace='www.amazon.com', http=None, clock=time):
        if (not all(isinstance(x, str) and x.strip() for x in (credential_id, credential_secret))
                or version not in TOKEN_ENDPOINTS or marketplace not in MARKETPLACES
                or not isinstance(partner_tag, str) or not re.fullmatch(r'[A-Za-z0-9-]{3,64}', partner_tag)):
            raise ValueError('Amazon Creators credentials, version, marketplace and partner tag required')
        self.credential_id, self.credential_secret = credential_id, credential_secret
        self.version, self.partner_tag, self.marketplace = version, partner_tag, marketplace
        self.http = http or httpx.Client(timeout=15, follow_redirects=False)
        self._owns_http = http is None
        self.clock = clock
        self._token, self._expires = None, 0

    def close(self):
        if self._owns_http:
            self.http.close()

    def _post(self, url, payload, *, headers=None, category):
        try:
            with self.http.stream('POST', url, json=payload,
                                  headers={**(headers or {}), 'User-Agent': 'Agent/DealPilotAI'}, timeout=15,
                                  follow_redirects=False) as response:
                if response.status_code != 200:
                    raise AmazonUnavailable(category)
                data = bytearray()
                for chunk in response.iter_bytes():
                    data.extend(chunk)
                    if len(data) > MAX_RESPONSE_BYTES:
                        raise AmazonUnavailable('RESPONSE_TOO_LARGE')
                result = json.loads(data, parse_float=Decimal)
                if not isinstance(result, dict):
                    raise ValueError('Invalid schema')
                return result
        except (httpx.HTTPError, ValueError, UnicodeError):
            raise AmazonUnavailable(category) from None

    def _access_token(self):
        now = self.clock()
        if self._token and now < self._expires:
            return self._token
        data = self._post(TOKEN_ENDPOINTS[self.version], {
            'grant_type': 'client_credentials', 'client_id': self.credential_id,
            'client_secret': self.credential_secret, 'scope': 'creatorsapi::default',
        }, category='AUTH_UNAVAILABLE')
        token, ttl = data.get('access_token'), data.get('expires_in')
        if (not isinstance(token, str) or not 1 <= len(token) <= 16384 or not token.isascii()
                or any(c.isspace() for c in token) or data.get('token_type', '').lower() != 'bearer'
                or type(ttl) is not int or not 60 <= ttl <= 3600):
            raise AmazonUnavailable('AUTH_UNAVAILABLE')
        self._token, self._expires = token, now + ttl - 30
        return token

    def search(self, keywords):
        if not isinstance(keywords, str) or not 1 <= len(keywords.strip()) <= 100:
            raise ValueError('Invalid search topic')
        data = self._post('https://creatorsapi.amazon/catalog/v1/searchItems', {
            'partnerTag': self.partner_tag, 'marketplace': self.marketplace,
            'keywords': keywords.strip(), 'itemCount': 5, 'availability': 'Available',
            'resources': ['itemInfo.title', 'offersV2.listings.price', 'offersV2.listings.availability',
                          'offersV2.listings.dealDetails', 'offersV2.listings.type'],
        }, headers={'Authorization': 'Bearer ' + self._access_token(),
                    'x-marketplace': self.marketplace}, category='CATALOG_UNAVAILABLE')
        try:
            items = data['searchResult']['items']
            if data.get('errors') or not isinstance(items, list) or len(items) > 10:
                raise ValueError('Invalid search results')
        except (KeyError, TypeError, ValueError):
            raise AmazonUnavailable('CATALOG_UNAVAILABLE') from None
        valid = []
        for item in items:
            try:
                valid.append(parse_offer(item, now=int(self.clock()), marketplace=self.marketplace,
                                         partner_tag=self.partner_tag))
            except ValueError:
                continue
        return valid
