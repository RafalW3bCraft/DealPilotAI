"""Buyer review in the real Flask application. Identity double and disposable PostgreSQL."""
import pytest
from sqlalchemy import text

from commerce.firebase_shopper_session import ShopperAuthenticationError
from commerce.terminal3_consent import migrate_consents
from tests.commerce.test_platform_routes import actor_client, post
from tests.commerce.test_platform_routes import platform  # noqa: F401
from tests.commerce.test_web_routes import _make_app
from tests.integration.test_tenant_reservations_postgres import postgres_inventory  # noqa: F401
from tests.integration.test_terminal3_procurement_postgres import AGENT, held


@pytest.fixture
def review_site(postgres_inventory, monkeypatch, tmp_path):
    directory, catalog, service = postgres_inventory
    migrate_consents(directory.engine)
    app = _make_app(monkeypatch, tmp_path, ENABLE_PLATFORM='true', ENABLE_SHOPPER_ACCOUNTS='true',
        ENABLE_MERCHANT_ACCOUNTS='false', PLATFORM_SCHEMA_MANAGED='true',
        COMMERCE_DATABASE_URL=directory.engine.url.render_as_string(hide_password=False),
        FIREBASE_PROJECT_ID='test-project', FIREBASE_API_KEY='public-key',
        FIREBASE_AUTH_DOMAIN='test-project.firebaseapp.com', FIREBASE_APP_ID='test-app',
        ENABLE_T3_QUOTE_REVIEW='true', T3_REVIEW_AGENT_DID=AGENT)

    class Identities:
        def resolve_session(self, token):
            if token not in {'buyer', 'merchant', 'admin', 'other'}:
                raise ShopperAuthenticationError('invalid')
            return token

    app.extensions['shopper_sessions'] = Identities()
    try:
        yield app, held(service)['id']
    finally:
        app.extensions['merchant_directory'].close()
        app.extensions['shopper_runtime'].close()
        app.extensions['browser_session_store'].close()
        app.commerce_storage.engine.dispose()
        app.data_manager.stop()


def paths(quote):
    return f'/reservations/{quote}/private-budget', f'/api/goods/quotes/{quote}/private-budget'


def test_review_requires_own_session_and_explicit_matching_terms(review_site):
    app, quote = review_site
    page, api = paths(quote)
    assert app.test_client().get(page).status_code == 302
    assert post(app.test_client(), api + '/confirm', {}).status_code == 401
    buyer = actor_client(app, 'buyer')
    assert page in buyer.get('/reservations').text
    review = buyer.get(page)
    assert review.status_code == 200 and review.cache_control.no_store
    assert 'USD 12.50' in review.text and 'Terminal 3' in review.text
    assert 'did:t3n:' not in review.text and 'frame-ancestors' in review.headers['Content-Security-Policy']
    code = review.text.split('data-review="')[1].split('"')[0]
    terms = {'review': code, 'consent': True}
    assert buyer.post(api+'/confirm', json=terms).status_code == 403
    # Even a second legitimate login by this buyer must review the choice afresh.
    assert post(actor_client(app, 'buyer'), api+'/confirm', terms).status_code == 409
    for body in ({}, {**terms, 'consent': 1}, {**terms, 'consent': False}, {**terms, 'review': '0'*64},
                 {**terms, 'budget': 9000}, {**terms, 'actor': 'other'}, {**terms, 'review': []}):
        assert post(buyer, api+'/confirm', body).status_code in (400, 409)
    for actor in ('merchant', 'admin', 'other'):
        other = actor_client(app, actor)
        assert page not in other.get('/reservations').text
        assert other.get(page).status_code == 403
        assert post(other, api+'/confirm', terms).status_code == 403
    for _ in range(2):
        assert post(buyer, api+'/confirm', terms).json == {'consent': 'recorded', 'invocation_authorized': False}
    assert post(actor_client(app, 'merchant'), api+'/withdraw', {}).status_code == 403
    assert post(buyer, api+'/withdraw', {'actor': 'buyer'}).status_code == 400
    assert 'Consent recorded' in buyer.get(page).text
    assert post(buyer, api+'/dispatch', {}).status_code == 404
    for _ in range(2):
        assert post(buyer, api+'/withdraw', {}).json == {'consent': 'withdrawn', 'invocation_authorized': False}
    assert post(buyer, api+'/confirm', terms).status_code == 409
    assert 'Consent withdrawn' in buyer.get(page).text
    r = app.extensions['tenant_reservations']
    assert r.get('buyer', quote)['payment_status'] == 'UNPAID'
    with r.engine.connect() as conn:
        assert conn.scalar(text("SELECT count(*) FROM platform_audit_events WHERE operation LIKE 't3_%'")) == 2


@pytest.mark.parametrize('change', ['cancel', 'expire', 'rotation', 'price'])
def test_withdrawal_survives_stale_quote_or_agent(review_site, postgres_inventory, change):
    from tests.commerce.test_merchant_catalog import product
    app, quote = review_site
    buyer = actor_client(app, 'buyer')
    page, api = paths(quote)
    terms = {'review': buyer.get(page).text.split('data-review="')[1].split('"')[0], 'consent': True}
    assert post(buyer, api+'/confirm', terms).status_code == 200
    r = app.extensions['tenant_reservations']
    if change == 'expire':
        expiry = r.get('buyer', quote)['expires_at']
        r.clock = lambda: expiry
    elif change == 'cancel':
        r.cancel('buyer', quote)
    elif change == 'rotation':
        app.extensions['t3_quote_review'].agent_did = 'did:t3n:'+'03'*20
    else:
        postgres_inventory[1].upsert('merchant', [product(price='13.00', stock=1)])
    assert page in buyer.get('/reservations').text
    assert 'Withdraw consent' in buyer.get(page).text
    assert post(buyer, api+'/confirm', terms).status_code == 409
    assert post(buyer, api+'/withdraw', {}).status_code == 200


def test_site_disabled_by_default(platform):
    app, _ = platform
    page, api = paths('a'*32)
    assert app.test_client().get(page).status_code == 404
    assert post(actor_client(app, 'shopper'), api+'/confirm', {}).status_code == 404


def test_review_verifies_schema_and_unavailable_storage(review_site, monkeypatch):
    from sqlalchemy.exc import OperationalError
    from commerce.terminal3_consent import verify_consent_schema
    app, quote = review_site
    gate = app.extensions['t3_quote_review']
    engine = gate.reservations.engine
    with engine.begin() as conn:
        conn.execute(text("UPDATE platform_migration_checksums SET checksum='changed' WHERE version=18"))
    with pytest.raises(RuntimeError, match='migration'):
        verify_consent_schema(engine)

    def unavailable(*args):
        raise OperationalError('sensitive internal details', {}, None)

    monkeypatch.setattr(gate, 'review', unavailable)
    response = actor_client(app, 'buyer').get(paths(quote)[0])
    assert response.status_code == 503 and 'sensitive' not in response.text


def test_review_requires_managed_storage(monkeypatch, platform):
    from types import SimpleNamespace
    from web.terminal3_review import configure_review
    app, _ = platform
    monkeypatch.setenv('ENABLE_T3_QUOTE_REVIEW', 'true')
    with pytest.raises(ValueError, match='managed'):
        configure_review(app, SimpleNamespace(PLATFORM_SCHEMA_MANAGED=False), app.extensions['tenant_reservations'])


def test_consent_rejects_changed_hold_even_with_same_quote(review_site):
    app, quote = review_site
    gate = app.extensions['t3_quote_review']
    terms = gate.preview('buyer', quote)
    with pytest.raises(ValueError, match='no longer current'):
        gate.confirm('buyer', quote, expected_agent=AGENT, commitment=terms['quote']['commitment'],
                     expected_expiry=terms['valid_until_secs'] + 1, consent=True)


def test_optional_consent_read_outage_preserves_reservation_controls(review_site, monkeypatch):
    from sqlalchemy.exc import OperationalError
    app, quote = review_site
    buyer = actor_client(app, 'buyer')
    assert 'PG store' in buyer.get(paths(quote)[0]).text

    def unavailable(*args):
        raise OperationalError('provider-private-error', {}, None)

    monkeypatch.setattr('web.terminal3_review._recorded_quotes', unavailable)
    for path in ('/reservations', '/reservations/' + quote):
        response = buyer.get(path)
        assert response.status_code == 200
        assert 'Private consent history is temporarily unavailable' in response.text
        assert 'provider-private-error' not in response.text
        assert 'Cancel quote or release hold' in response.text
        assert paths(quote)[0] in response.text
    assert post(buyer, f'/api/goods/quotes/{quote}/cancel', {}).status_code == 200


def test_owner_login_binding_rechecks_consent_session_and_signout(review_site):
    from web.terminal3_review import owner_login_binding
    app, quote = review_site
    bob = actor_client(app, 'buyer')
    page, api = paths(quote)
    code = bob.get(page).text.split('data-review="')[1].split('"')[0]
    cookie = bob.get_cookie('__session').value
    with app.test_request_context(page, headers={'Cookie': '__session='+cookie}):
        with pytest.raises(PermissionError):
            owner_login_binding(quote)
    assert post(bob, api+'/confirm', dict(review=code, consent=True)).status_code == 200
    with app.test_request_context(page, headers={'Cookie': '__session='+cookie}):
        binding = owner_login_binding(quote)
        assert len(binding) == 64 and binding not in (code, cookie)
        assert binding == owner_login_binding(quote)
        app.extensions['browser_session_store'].revoke(cookie)
        with pytest.raises(PermissionError, match='changed'):
            owner_login_binding(quote)
    signed_in = actor_client(app, 'buyer')
    cookie = signed_in.get_cookie('__session').value
    with app.test_request_context(page, headers={'Cookie': '__session='+cookie}):
        assert owner_login_binding(quote) != binding
        app.extensions['t3_quote_review'].revoke('buyer', quote)
        with pytest.raises(ValueError):
            owner_login_binding(quote)
