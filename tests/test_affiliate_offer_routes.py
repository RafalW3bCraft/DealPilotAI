"""Public referral page, truthful empty states, escaping and merchant isolation."""
from pathlib import Path

from flask import Flask
from bs4 import BeautifulSoup

from web.affiliate_offers import register_affiliate_offers
from tests.commerce.test_affiliate_offers import cache, offer


def app(store=None):
    root = Path(__file__).resolve().parents[1]
    application = Flask(__name__, template_folder=str(root/'templates'), static_folder=str(root/'static'))
    register_affiliate_offers(application, store)
    return application


def test_disabled_feed_never_invents_products():
    client = app().test_client()
    response = client.get('/offers')
    assert response.status_code == 200 and b'not available yet' in response.data
    assert response.headers['Cache-Control'] == 'no-store'
    assert client.get('/api/affiliate-offers').status_code == 503
    assert client.post('/api/affiliate-offers', json={}).status_code == 405


def test_provider_content_is_escaped_and_referral_is_external(tmp_path):
    store, now = cache(tmp_path)
    item = offer(now[0]); item['title'] = '<script>alert("x")</script>'
    assert store.complete(store.claim(), [item])
    client = app(store).test_client()
    page = client.get('/offers')
    assert b'<script>alert' not in page.data and b'&lt;script&gt;' in page.data
    assert b'sponsored nofollow noopener noreferrer' in page.data
    assert b'As an Amazon Associate' in page.data
    # Navigation can explain checkout limitations; the referral itself must not
    # offer an internal cart/payment action or submit a purchase form.
    html = BeautifulSoup(page.data, 'html.parser')
    assert not html.select('form')
    assert not any(link.get('href', '').startswith(('/checkout', '/cart', '/api/goods'))
                   for link in html.select('a[href]'))
    now[0] += 18000
    assert client.get('/api/affiliate-offers').json == {'available': True, 'offers': []}
    assert b'No current offers' in client.get('/offers').data
