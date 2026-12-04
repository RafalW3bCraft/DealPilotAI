"""Explicit isolated evaluation data, never startup seeds or commercial stock."""
from __future__ import annotations

import hashlib
import json
import re
from collections.abc import Mapping
from sqlalchemy import inspect, text
from sqlalchemy.engine import make_url

from commerce.schemas import CatalogProduct

SAMPLE_DATABASE = 'dealpilot_reactive_sample'
SAMPLE_SLUG = 'reactive-sample-cables'
_MARKER = 'DealPilotAI Reactive PriceGuard isolated sample v1'
_SOURCE_MARKER = 'DealPilotAI Reactive PriceGuard source kit evaluation v1'
_CATALOGS = {
    'cables': (_MARKER, SAMPLE_SLUG, 'SAMPLE · Reactive cable evaluation'),
    'source-kit': (_SOURCE_MARKER, 'reactive-sample-source-kit', 'SAMPLE · Website source evaluation'),
}
# Chromium/Fetch restricted ports above our existing unprivileged-port floor.
# https://chromium.googlesource.com/chromium/src/+/main/net/base/port_util.cc
_BROWSER_RESTRICTED_PORTS = frozenset({1719,1720,1723,2049,3659,4045,5060,5061,
    6000,6566,6665,6666,6667,6668,6669,6697,10080})


def _catalog(kind):
    if not isinstance(kind, str) or kind not in _CATALOGS:
        raise ValueError('Explicit cables or source-kit evaluation catalog required')
    return _CATALOGS[kind]


def validate_sample_url(value):
    """No remote host, socket/default DB, schema injection or commerce .env fallback."""
    try:
        if not isinstance(value, str) or not value:
            raise ValueError('missing')
        url = make_url(value)
        if (url.get_backend_name() != 'postgresql' or url.host not in {'127.0.0.1', 'localhost', '::1'}
                or url.database != SAMPLE_DATABASE or url.query or not url.username):
            raise ValueError('scope')
        return url
    except Exception:
        raise ValueError('Explicit loopback PostgreSQL database dealpilot_reactive_sample required') from None


def sample_products(catalog_kind='cables'):
    """Original synthetic descriptions; the stock numbers have no commercial meaning."""
    _catalog(catalog_kind)
    if catalog_kind == 'source-kit':
        return [CatalogProduct(sku='DP-WEB-SOURCE-001', title='SAMPLE · Website & Web App Source Kit',
            description='Original editable HTML, CSS and JavaScript: a studio landing page and local project-brief builder. '
                'Isolated evaluation only; not for sale. No hosting, managed support or delivery promise.',
            price='9.00', currency='USD', stock=0, category='Websites and web apps', version=1,
            rights_evidence='Original MIT-licensed source in docs/pilot/offerings/kits/website-webapp-starter. '
                'USD9 is an evaluation reference, not an approved commercial price.',
            active=True, offering_type='service', accepting_orders=True,
            service_scope='One nonexclusive MIT-licensed source bundle; no backend, authentication, database or payments.',
            delivery_terms='Read-only evaluation. Ordering and payments are disabled; no delivery commitment.')]
    values = [
        ('SAMPLE-CABLE-1', 'USB-C everyday cable', '9.00', 'One-metre sample USB-C cable option.'),
        ('SAMPLE-CABLE-2', 'USB-C braided cable', '12.00', 'Two-metre sample braided USB-C cable option.'),
        ('SAMPLE-CABLE-3', 'USB-C travel cable', '18.00', 'Compact sample USB-C travel cable option.'),
    ]
    return [CatalogProduct(sku=sku, title='SAMPLE · ' + title,
        description=description + ' Synthetic evaluation data only; not for sale. No physical stock or delivery promise.',
        price=price, currency='USD', stock=10, category='sample cables', version=1,
        rights_evidence='Original synthetic evaluation copy; not a real merchant offering.', active=True)
        for sku, title, price, description in values]


def profile_environment(environ, *, port, catalog_kind='cables'):
    _, slug, _ = _catalog(catalog_kind)
    if not isinstance(environ, Mapping) or type(port) is not int or not 1024 <= port <= 65535:
        raise ValueError('Explicit profile configuration and loopback port required')
    if port in _BROWSER_RESTRICTED_PORTS:
        raise ValueError('Choose a browser-compatible loopback HTTP port, for example 5080')
    validate_sample_url(environ.get('COMMERCE_DATABASE_URL'))
    required = ('FLASK_SECRET_KEY','FIREBASE_PROJECT_ID','FIREBASE_API_KEY','FIREBASE_AUTH_DOMAIN','FIREBASE_APP_ID')
    if any(not isinstance(environ.get(key), str) or not environ[key].strip() for key in required):
        raise ValueError('Explicit private session secret and Firebase web configuration required')
    if len(environ['FLASK_SECRET_KEY']) < 32 or environ['FLASK_SECRET_KEY'] == 'demo-only-insecure-secret':
        raise ValueError('Private session secret of at least 32 characters required')
    values = {key: environ[key] for key in required}
    values.update(COMMERCE_DATABASE_URL=environ['COMMERCE_DATABASE_URL'], DATABASE_URL='',
        PYTHON_DOTENV_DISABLED='1', DEMO_MODE='true', PLATFORM_SCHEMA_MANAGED='true',
        ENABLE_PLATFORM='true', ENABLE_SHOPPER_ACCOUNTS='true', ENABLE_PUBLIC_ACCOUNTS='false',
        ENABLE_MERCHANT_ACCOUNTS='false', ENABLE_MERCHANT_CHECKOUT='false',
        PRIMARY_STORE_SLUG=slug, APP_BASE_URL=f'http://127.0.0.1:{port}', PREFERRED_URL_SCHEME='http',
        FLASK_HOST='127.0.0.1', FLASK_PORT=str(port),
        ENABLE_TENANT_PAYPAL_SANDBOX='false', ENABLE_QDAY_TESTNET_CHECKOUT='false',
        ENABLE_EXTERNAL_AFFILIATE='false', ENABLE_AMAZON_CREATORS='false', ENABLE_CMC='false',
        ENABLE_TELEGRAPH='false', FLAGSMITH_EXPERIMENT_ENABLED='false',
        ENABLE_REACTIVE_WORKSPACE='false', REACTIVE_HISTORY_DATABASE_URL='',
        DISABLE_UNVERIFIED_AMAZON_SCRAPING='true', AI_PROVIDER='', OPENAI_API_KEY='',
        FEATHERLESS_API_KEY='', PAYPAL_CLIENT_ID='', PAYPAL_CLIENT_SECRET='', PAYPAL_WEBHOOK_ID='',
        TELEGRAM_BOT_TOKEN='', BOT_TOKEN='', DASHBOARD_TOKEN='', AMAZON_AFFILIATE_ID='',
        FLAGSMITH_ENVIRONMENT_KEY='', FLAGSMITH_IDENTITY_SECRET='', QDAY_CHECKOUT_MANIFEST='',
        LEGACY_GUEST_CUTOVER_UNTIL='0')
    return values


def sample_request_policy(method, path, *, wallet_registered=False):
    """No HTTP path in the sample app can dispatch inference or transactions."""
    if path == '/api/ai/recommend':
        return 503, 'Only separately approved event-worker inference is available in this sample profile'
    if (wallet_registered is True and method == 'POST' and re.fullmatch(
            r'/api/workspace/reactive/wallet/[a-f0-9]{32}/(?:begin|submitted|lock)',path)):
        # The opt-in blueprint separately enforces verified ownership, loopback,
        # CSRF, same origin and the journal's inactive-until-reviewed preflight.
        return None
    if method not in {'GET','HEAD','OPTIONS'} and path not in {'/api/shopper/session','/api/shopper/logout'}:
        return 403, 'Sample profile is read-only outside verified sign-in and sign-out'
    return None


def _manifest_digest(catalog_kind='cables'):
    data = [item.model_dump(mode='json') for item in sample_products(catalog_kind)]
    return hashlib.sha256(json.dumps(data,sort_keys=True,separators=(',',':')).encode()).hexdigest()


def verify_sample_directory(directory):
    """Read-only startup gate. No implicit migrations, seeding or stock resets."""
    validate_sample_url(directory.engine.url.render_as_string(hide_password=False))
    with directory.engine.connect() as conn:
        if not inspect(conn).has_table('reactive_sample_profile'):
            raise RuntimeError('Initialize the isolated sample profile explicitly before serving')
        rows = conn.execute(text('SELECT marker,manifest_sha256,owner_uid,organization_id FROM reactive_sample_profile')).mappings().all()
        if len(rows) != 1:
            raise RuntimeError('Isolated sample profile identity mismatch')
        kind = next((kind for kind, details in _CATALOGS.items() if details[0] == rows[0]['marker']), None)
        if kind is None or rows[0]['manifest_sha256'] != _manifest_digest(kind):
            raise RuntimeError('Isolated sample profile identity mismatch')
        return dict(rows[0], catalog_kind=kind, store_slug=_catalog(kind)[1])


def initialize_sample(db_url, owner_uid, *, verify_identity, catalog_kind='cables'):
    """Explicit operator bootstrap, only after real verified Firebase UID lookup.

    The supplied callable is Firebase Admin's get_user in the operator CLI. Tests
    may inject an identity double; no fake identity path is exposed to the app.
    """
    _catalog(catalog_kind)
    validate_sample_url(db_url)
    from commerce.merchant_directory import _actor
    _actor(owner_uid)
    if not callable(verify_identity):
        raise ValueError('Firebase identity verification required')
    try:
        identity = verify_identity(owner_uid)
    except Exception:
        raise PermissionError('Verified Firebase identity unavailable') from None
    if (getattr(identity, 'uid', None) != owner_uid or getattr(identity, 'email_verified', None) is not True
            or getattr(identity, 'disabled', None) is not False):
        raise PermissionError('Enabled verified Firebase UID required')
    return _initialize_verified_sample(db_url, owner_uid, catalog_kind)


def _initialize_verified_sample(db_url, owner_uid, catalog_kind='cables'):
    marker, slug, name = _catalog(catalog_kind)
    from sqlalchemy import create_engine
    from commerce.storage import CommerceStorage
    from commerce.platform_migrations import migrate_platform
    from commerce.merchant_directory import MerchantDirectory
    from commerce.merchant_catalog import MerchantCatalog
    from commerce.reactive_advice import migrate_advice
    from commerce.reactive_operations import migrate_operations
    from commerce.reactive_foreground_store import migrate_foreground
    # Reuse only an explicitly marked completed profile; never adopt or overwrite
    # an existing database's merchant records, inventory or partial initialization.
    probe = create_engine(db_url, hide_parameters=True)
    try:
        with probe.connect() as conn:
            names = set(inspect(conn).get_table_names())
        if names:
            existing = type('DirectoryReference', (), {'engine': probe})()
            record = verify_sample_directory(existing)
            if record['owner_uid'] != owner_uid:
                raise PermissionError('Sample profile belongs to another verified UID')
            if record['catalog_kind'] != catalog_kind:
                raise PermissionError('Retained sample catalog cannot be switched or overwritten')
            return record
    finally:
        probe.dispose()
    core = CommerceStorage(db_url)
    core.engine.dispose()
    migrate_platform(db_url)
    directory = MerchantDirectory(db_url, create_schema=False)
    try:
        directory.bootstrap_platform_owner(owner_uid)
        organization = directory.apply(owner_uid, name, slug)
        directory.decide(owner_uid, organization, 'approved', 'Isolated synthetic evaluation profile, not commerce')
        catalog = MerchantCatalog(directory.catalog_accounts(owner_uid, organization))
        for product in sample_products(catalog_kind):
            catalog.create(owner_uid, product)
        migrate_advice(directory.engine)
        migrate_operations(directory.engine)
        migrate_foreground(directory.engine)
        with directory.engine.begin() as conn:
            conn.exec_driver_sql('''CREATE TABLE reactive_sample_profile (
                marker TEXT PRIMARY KEY,manifest_sha256 VARCHAR(64) NOT NULL,
                owner_uid VARCHAR(64) NOT NULL,organization_id VARCHAR(64) NOT NULL)''')
            conn.execute(text('''INSERT INTO reactive_sample_profile(marker,manifest_sha256,owner_uid,organization_id)
                VALUES(:marker,:manifest,:owner,:organization)'''),
                {'marker': marker,'manifest':_manifest_digest(catalog_kind),'owner':owner_uid,'organization':organization})
        return verify_sample_directory(directory)
    finally:
        directory.close()
