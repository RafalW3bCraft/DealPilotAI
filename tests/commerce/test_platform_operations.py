"""Owner-only operational counts; no provider IO or payment state mutation."""
from sqlalchemy import insert, select

from commerce.browser_sessions import browser_sessions
from commerce.merchant_catalog import MerchantCatalog
from commerce.request_limits import request_windows
from commerce.tenant_orders import TenantOrders
from commerce.tenant_reservations import tenant_orders
from tests.commerce.test_merchant_catalog import product
from tests.commerce.test_platform_routes import platform, actor_client  # noqa: F401
from tests.commerce.test_tenant_orders import SandboxGateway


def test_operations_page_and_api_require_verified_platform_owner(platform):
    app, _ = platform
    for path in ['/owner/operations', '/api/owner/operations']:
        anonymous = app.test_client().get(path)
        assert anonymous.status_code == (401 if path.startswith('/api/') else 302)
        if anonymous.status_code == 302:
            assert '/shopper/account' in anonymous.location
        assert actor_client(app, 'merchant').get(path).status_code == 403
        assert actor_client(app, 'shopper').get(path).status_code == 403
        result = actor_client(app, 'owner').get(path)
        assert result.status_code == 200
        assert result.headers['Cache-Control'] == 'no-store'


def test_empty_catalog_and_disabled_payment_are_honest_diagnostics(platform):
    app, _ = platform
    owner = actor_client(app, 'owner')
    result = owner.get('/api/owner/operations').json
    assert result['catalog']['published_offerings'] == 0
    assert result['payments']['sandbox_dispatch_configured'] is False
    assert result['payments']['live_money_supported'] is False
    assert result['production_readiness_certified'] is False
    assert b'No published offerings' in owner.get('/owner/operations').data
    assert b'Operations' in owner.get('/owner').data


def test_counts_preserve_ambiguous_orders_and_show_cleanup_backlog(platform):
    app, directory = platform
    org = directory.apply('merchant', 'Real store', 'real-store')
    directory.decide('owner', org, 'approved', 'Test approval')
    catalog = MerchantCatalog(directory.catalog_accounts('merchant', org))
    catalog.create('merchant', product(stock=1))
    reservations = app.extensions['tenant_reservations']
    quote = reservations.quote('shopper', 'real-store', 'SKU-1', 1, 'operations')
    reservations.reserve('shopper', quote['id'])
    class AmbiguousGateway(SandboxGateway):
        def create_order(self, **kwargs):
            raise TimeoutError('synthetic ambiguous outcome')
    orders = TenantOrders(reservations, gateway=AmbiguousGateway(), recipients={org: 'MERCHANT12345'})
    app.extensions['tenant_orders'] = orders
    order = orders.prepare('shopper', quote['id'])
    orders.dispatch('shopper', order['id'])
    with directory.engine.begin() as conn:
        conn.execute(insert(browser_sessions).values(token_hash='ab' * 32, payload='synthetic',
                                                    version=1, expires_at=1))
        conn.execute(insert(request_windows).values(key_hash='cd' * 32, window_start=0, count=1, expires_at=1))
        before = conn.execute(select(tenant_orders)).mappings().all()
    owner = actor_client(app, 'owner')
    report = owner.get('/api/owner/operations').json
    assert report['catalog']['approved_stores'] == 1 and report['catalog']['published_offerings'] == 1
    assert report['payments']['states'] == {'REQUIRES_REVIEW': 1}
    assert report['payments']['requires_review'] == 1
    assert report['cleanup']['expired_sessions'] >= 1 and report['cleanup']['expired_quota_windows'] >= 1
    assert report['payments']['sandbox_dispatch_configured'] is True
    assert b'Never release uncertain payment inventory by age' in owner.get('/owner/operations').data
    with directory.engine.connect() as conn:
        assert conn.execute(select(tenant_orders)).mappings().all() == before
    assert catalog.products('merchant')[0].stock == 1
    assert directory.published_products('real-store')[0].stock == 0
