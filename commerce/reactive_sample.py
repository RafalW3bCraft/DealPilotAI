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


def sample_products():
    """Original synthetic descriptions; the stock numbers have no commercial meaning."""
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


def profile_environment(environ, *, port):
    if not isinstance(environ, Mapping) or type(port) is not int or not 1024 <= port <= 65535:
        raise ValueError('Explicit profile configuration and loopback port required')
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
        PRIMARY_STORE_SLUG=SAMPLE_SLUG, APP_BASE_URL=f'http://127.0.0.1:{port}', PREFERRED_URL_SCHEME='http',
        FLASK_HOST='127.0.0.1', FLASK_PORT=str(port),
        ENABLE_TENANT_PAYPAL_SANDBOX='false', ENABLE_QDAY_TESTNET_CHECKOUT='false',
        ENABLE_EXTERNAL_AFFILIATE='false', ENABLE_AMAZON_CREATORS='false', ENABLE_CMC='false',
        ENABLE_TELEGRAPH='false', FLAGSMITH_EXPERIMENT_ENABLED='false',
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


def _manifest_digest():
    data = [item.model_dump(mode='json') for item in sample_products()]
    return hashlib.sha256(json.dumps(data,sort_keys=True,separators=(',',':')).encode()).hexdigest()


def verify_sample_directory(directory):
    """Read-only startup gate. No implicit migrations, seeding or stock resets."""
    validate_sample_url(directory.engine.url.render_as_string(hide_password=False))
    with directory.engine.connect() as conn:
        if not inspect(conn).has_table('reactive_sample_profile'):
            raise RuntimeError('Initialize the isolated sample profile explicitly before serving')
        rows = conn.execute(text('SELECT marker,manifest_sha256,owner_uid,organization_id FROM reactive_sample_profile')).mappings().all()
        if len(rows) != 1 or rows[0]['marker'] != _MARKER or rows[0]['manifest_sha256'] != _manifest_digest():
            raise RuntimeError('Isolated sample profile identity mismatch')
        return dict(rows[0])


def initialize_sample(db_url, owner_uid, *, verify_identity):
    """Explicit operator bootstrap, only after real verified Firebase UID lookup.

    The supplied callable is Firebase Admin's get_user in the operator CLI. Tests
    may inject an identity double; no fake identity path is exposed to the app.
    """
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
    return _initialize_verified_sample(db_url, owner_uid)


def _initialize_verified_sample(db_url, owner_uid):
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
            return record
    finally:
        probe.dispose()
    core = CommerceStorage(db_url)
    core.engine.dispose()
    migrate_platform(db_url)
    directory = MerchantDirectory(db_url, create_schema=False)
    try:
        directory.bootstrap_platform_owner(owner_uid)
        organization = directory.apply(owner_uid, 'SAMPLE · Reactive cable evaluation', SAMPLE_SLUG)
        directory.decide(owner_uid, organization, 'approved', 'Isolated synthetic evaluation profile, not commerce')
        catalog = MerchantCatalog(directory.catalog_accounts(owner_uid, organization))
        for product in sample_products():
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
                {'marker': _MARKER,'manifest':_manifest_digest(),'owner':owner_uid,'organization':organization})
        return verify_sample_directory(directory)
    finally:
        directory.close()
