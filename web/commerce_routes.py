"""DealPilot commerce blueprint: two-lane shop (merchant PayPal checkout +
external affiliate links), AI recommend API, cart quotes, PayPal
return/cancel, orders, merchant dashboard, and the PayPal webhook.

All heavy dependencies (commerce, ai, paypal_checkout) are imported lazily
inside the service factory with per-module try/except so this blueprint
imports cleanly while sibling packages are still being built; a missing lane
returns 503 on its endpoints, never a fake success.
"""
import collections.abc as _abc
import hashlib
import hmac
import json
import logging
import threading
import time
from urllib.parse import urlparse

import httpx
from flask import (
    Blueprint,
    current_app,
    jsonify,
    redirect,
    render_template,
    request,
    session,
    url_for,
)

from web import views as vm
from web.auth import (
    MERCHANT_SESSION_KEY,
    MERCHANT_SESSION_TTL_SECONDS,
    csrf_token,
    current_actor_id,
    ensure_actor,
    is_merchant,
    require_merchant,
    verify_csrf,
)

logger = logging.getLogger(__name__)

CATALOG_PATH = 'config/merchant_catalog.json'
MERCHANT_NAME = 'DealPilot Demo Merchant'

ALLOWED_WEBHOOK_EVENTS = {
    'PAYMENT.CAPTURE.COMPLETED',
    'PAYMENT.CAPTURE.PENDING',
    'PAYMENT.CAPTURE.DENIED',
    'CHECKOUT.ORDER.APPROVED',
    'CHECKOUT.PAYMENT-APPROVAL.REVERSED',
}

PAYPAL_API_BASE = {
    'sandbox': 'https://api-m.sandbox.paypal.com',
}

# Exception names the commerce package defines; resolved lazily so the
# module imports even while commerce/ does not exist yet.
_COMMERCE_ERRORS = {}


def _commerce_exceptions():
    """Resolve commerce exception classes, falling back to the offline set."""
    if _COMMERCE_ERRORS:
        return _COMMERCE_ERRORS
    from web import catalog_data as offline
    names = [
        'QuoteNotFound', 'QuoteExpired', 'QuoteStale', 'QuoteNotOpen',
        'ForbiddenBuyer', 'NotApproved', 'AmountMismatch', 'CheckoutError',
        'AmbiguousCheckoutError',
    ]
    try:
        import commerce.exceptions as ce  # type: ignore
        for n in names:
            _COMMERCE_ERRORS[n] = getattr(ce, n, getattr(offline, n))
    except Exception:
        for n in names:
            _COMMERCE_ERRORS[n] = getattr(offline, n)
    return _COMMERCE_ERRORS


def _err(name):
    return _commerce_exceptions()[name]


class _CartErrorBase(Exception):
    pass


def _cart_errors():
    """Real commerce CartError classes (400-worthy) + fallback ValueError."""
    try:
        from commerce.exceptions import CartError, PolicyError  # type: ignore
        return (CartError, PolicyError)
    except Exception:
        return (ValueError,)


def _get(obj, name, default=None):
    """Attribute/key access that never resolves dict methods (e.g. 'items')."""
    if isinstance(obj, _abc.Mapping):
        return obj[name] if name in obj else default
    return getattr(obj, name, default)


def _storage_supports(storage, style):
    """Probe the real CommerceStorage signature style for get_attempt etc."""
    import inspect
    try:
        params = inspect.signature(storage.get_attempt).parameters
        return style in params
    except (TypeError, ValueError):
        return False


def _fetch_attempt(storage, key):
    """Fetch an attempt by attempt_id(pk), request_id, or paypal_order_id,
    adapting to both the real CommerceStorage (keyword style) and the
    offline InMemoryCommerceStorage (single-key style). Returns a plain dict."""
    attempt = None
    if _storage_supports(storage, 'paypal_order_id'):
        try:
            attempt = storage.get_attempt(paypal_order_id=key)
        except Exception:
            attempt = None
        if attempt is None:
            try:
                attempt = storage.get_attempt(attempt_id=int(key))
            except (TypeError, ValueError):
                attempt = None
            except Exception:
                attempt = None
        if attempt is None:
            try:
                attempt = storage.get_attempt(request_id=key)
            except Exception:
                attempt = None
    else:
        try:
            attempt = storage.get_attempt(key)
        except Exception:
            attempt = None
    return _row_to_attempt_dict(attempt)


def _webhook_order_id(event):
    resource = event.get('resource') or {}
    related = (
        (resource.get('supplementary_data') or {}).get('related_ids') or {}
    )
    order_id = related.get('order_id')
    if order_id:
        return str(order_id)[:64]
    if event.get('event_type') in {
        'CHECKOUT.ORDER.APPROVED',
        'CHECKOUT.PAYMENT-APPROVAL.REVERSED',
    }:
        return str(resource.get('id') or '')[:64] or None
    return None


def _process_webhook_event(storage, checkout, event_id):
    if checkout is None or not storage.claim_event(event_id):
        return False
    event = storage.get_event(event_id)
    try:
        if event is None or not event.paypal_order_id:
            raise ValueError('MissingPayPalOrderReference')
        attempt = _fetch_attempt(storage, event.paypal_order_id)
        if attempt is None:
            raise LookupError('CheckoutAttemptNotFound')

        result = checkout.reconcile(attempt['attempt_id'])
        if event.event_type == 'CHECKOUT.PAYMENT-APPROVAL.REVERSED':
            status = (result or {}).get('status')
            if status not in {'PAID', 'CAPTURE_PENDING', 'REQUIRES_REVIEW'}:
                storage.set_attempt_status(
                    attempt['attempt_id'],
                    'FAILED',
                    ('ORDER_CREATED', 'AWAITING_BUYER_APPROVAL', 'APPROVED'),
                )
        storage.finish_event(event_id, 'COMPLETED')
        return True
    except Exception as exc:
        storage.finish_event(event_id, 'RETRYABLE', type(exc).__name__)
        logger.error(
            'webhook reconciliation deferred event=%s category=%s',
            event_id,
            type(exc).__name__,
        )
        return False


def process_pending_webhook_events(storage, checkout, limit=100):
    """Retry durable verified events; intended for a scheduled worker/CLI."""
    completed = 0
    for event in storage.list_retryable_events(limit=limit):
        if _process_webhook_event(
            storage, checkout, event['provider_event_id']
        ):
            completed += 1
    return completed


def _row_to_attempt_dict(attempt):
    """Normalize any attempt representation (ORM row / dict / object) to a
    plain dict with attempt_id (int pk), buyer_id, status, timestamps."""
    if attempt is None:
        return None
    if isinstance(attempt, dict):
        d = dict(attempt)
        if 'attempt_id' not in d and 'id' in d:
            d['attempt_id'] = d['id']
        return d
    return {
        'attempt_id': _get(attempt, 'id'),
        'buyer_id': _get(attempt, 'buyer_id', ''),
        'request_id': _get(attempt, 'request_id', ''),
        'paypal_order_id': _get(attempt, 'paypal_order_id'),
        'status': _get(attempt, 'status', ''),
        'created_at': _get(attempt, 'created_at'),
        'updated_at': _get(attempt, 'updated_at'),
    }


def _fetch_capture(storage, attempt_pk):
    """Capture row for an attempt across storage variants -> plain dict."""
    try:
        if hasattr(storage, 'get_capture_for_attempt'):
            cap = storage.get_capture_for_attempt(attempt_pk)
        else:
            cap = storage.get_capture(attempt_id=attempt_pk)
    except Exception:
        cap = None
    if cap is None:
        return None
    if isinstance(cap, dict):
        return dict(cap)
    return {
        'paypal_capture_id': _get(cap, 'paypal_capture_id', ''),
        'amount': _get(cap, 'amount'),
        'currency': _get(cap, 'currency', ''),
        'status': _get(cap, 'status', ''),
        'verified_at': _get(cap, 'verified_at'),
    }


def _quote_to_dict(storage, quote_id):
    """Load a quote as a plain dict regardless of storage row type."""
    row = storage.get_quote(quote_id)
    if row is None:
        return None
    if isinstance(row, dict):
        return dict(row)
    if hasattr(storage, 'quote_to_data'):
        try:
            data = storage.quote_to_data(row)
            if hasattr(data, 'model_dump'):
                return data.model_dump()
        except Exception:
            pass
    if hasattr(row, 'model_dump'):
        return row.model_dump()
    # ORM row fallback
    items = _get(row, 'items_json', []) or []
    if isinstance(items, str):
        items = json.loads(items)
    return {
        'quote_id': _get(row, 'quote_id'),
        'actor_id': _get(row, 'actor_id', ''),
        'currency': _get(row, 'currency', 'USD'),
        'items': items,
        'total': _get(row, 'total'),
        'status': _get(row, 'status', 'OPEN'),
        'expires_at': _get(row, 'expires_at'),
    }


class _RateBucket:
    """Simple in-process fixed-window rate limiter (per actor)."""

    def __init__(self, limit_per_minute=20):
        self.limit = limit_per_minute
        self._hits = {}
        self._lock = threading.Lock()

    def allow(self, key):
        now = time.time()
        with self._lock:
            window = [t for t in self._hits.get(key, []) if now - t < 60]
            if len(window) >= self.limit:
                self._hits[key] = window
                return False
            window.append(now)
            self._hits[key] = window
            return True


# ---------------------------------------------------------------------------
# Service factory
# ---------------------------------------------------------------------------

_services_lock = threading.Lock()


def _build_services(config):
    """Create/cache lane services on current_app.extensions['dealpilot'].
    Each lane is independent; failures log and disable only that lane."""
    app = current_app
    ext = app.extensions.setdefault('dealpilot', {})
    if ext.get('services_built'):
        return ext
    # The first browser request and a parallel probe both enter this factory.
    # Two SQLite create_all calls then race, and the loser used to disable
    # durable storage for the whole process.
    _services_lock.acquire()
    try:
        if ext.get('services_built'):
            return ext
        return _populate_services(config, app, ext)
    finally:
        _services_lock.release()


def _populate_services(config, app, ext):
    ext['config'] = config

    # Catalog lane
    catalog = None
    if 'merchant_directory' in app.extensions:
        from commerce.published_catalog import PublishedCatalog
        catalog = PublishedCatalog(app.extensions['merchant_directory'],
                                   getattr(config, 'PRIMARY_STORE_SLUG', ''))
    if catalog is None and not getattr(config, 'DEMO_MODE', False):
        from commerce.catalog import EmptyCatalog
        catalog = EmptyCatalog()
    elif catalog is None:
        try:
            from commerce.catalog import Catalog  # type: ignore
            catalog = Catalog(CATALOG_PATH)
        except Exception as e:
            logger.warning(f'DealPilot: offline catalog unavailable ({e}); using offline fallback')
            try:
                from web.catalog_data import SimpleCatalog
                catalog = SimpleCatalog(CATALOG_PATH)
            except Exception as e2:
                logger.error(f'DealPilot: offline catalog also failed: {e2}')
                catalog = None
    ext['catalog'] = catalog

    # Storage lane. Payment records must be durable: when checkout is possible
    # (PayPal creds configured and merchant checkout enabled) a storage failure
    # disables checkout entirely rather than falling back to process-local
    # memory. In-memory storage is permitted ONLY when checkout can never run
    # (DEMO_MODE, checkout disabled, or no PayPal credentials) so the demo UI
    # and deterministic-AI pages still work offline.
    storage = getattr(app, 'commerce_storage', None)
    if storage is None:
        checkout_configured = bool(
            getattr(config, 'ENABLE_MERCHANT_CHECKOUT', True)
            and getattr(config, 'PAYPAL_CLIENT_ID', '')
            and getattr(config, 'PAYPAL_CLIENT_SECRET', '')
            and not getattr(config, 'DEMO_MODE', False)
        )
        try:
            from commerce.storage import CommerceStorage  # type: ignore
            storage = CommerceStorage(config.COMMERCE_DATABASE_URL)
            logger.info('DealPilot: commerce.storage.CommerceStorage ready')
        except Exception as e:
            if checkout_configured:
                logger.error(
                    f'DealPilot: durable storage unavailable ({e}) and checkout '
                    'is configured - REFUSING in-memory payment storage; '
                    'checkout lane disabled (catalog/AI lanes unaffected)'
                )
                storage = None
            else:
                logger.warning(
                    f'DealPilot: commerce.storage unavailable ({e}); using '
                    'in-memory storage (checkout not configured, demo only)'
                )
                from web.catalog_data import InMemoryCommerceStorage
                storage = InMemoryCommerceStorage(config.COMMERCE_DATABASE_URL)
        if storage is not None:
            try:
                app.commerce_storage = storage
            except Exception:
                pass
    ext['storage'] = storage
    # Durability gate: payment records must never live in process memory when
    # checkout is possible. In-memory storage is acceptable only while checkout
    # is unconfigured (demo/catalog browsing). Detect it structurally so this
    # holds regardless of which storage class was imported.
    if storage is not None:
        from web.catalog_data import InMemoryCommerceStorage as _IM
        if isinstance(storage, _IM):
            ext['storage_durable'] = False
        else:
            ext['storage_durable'] = True
    else:
        ext['storage_durable'] = False

    if (getattr(config, 'DEMO_MODE', False) and catalog is not None
            and storage is not None and 'merchant_directory' not in app.extensions):
        try:
            storage.upsert_products(catalog.list_products(active_only=False))
        except Exception as e:
            logger.warning(f'DealPilot: upsert_products failed (non-fatal): {e}')

    # Cart lane
    cart_service = None
    if catalog is not None and storage is not None:
        try:
            from commerce.cart_service import CartService  # type: ignore
            cart_service = CartService(catalog, storage, config)
            logger.info('DealPilot: commerce.cart_service.CartService loaded')
        except Exception as e:
            logger.warning(f'DealPilot: commerce.cart_service unavailable ({e}); using offline cart')
            from web.catalog_data import SimpleCartService
            cart_service = SimpleCartService(catalog, storage, config)
    ext['cart_service'] = cart_service

    # AI lane
    ai_service = None
    if catalog is not None:
        try:
            from ai.agent import AIShoppingService  # type: ignore
            from web.market_references import configured_market_service
            ai_service = AIShoppingService(config, catalog, market_service=configured_market_service(app, config))
            logger.info('DealPilot: ai.agent.AIShoppingService loaded')
        except Exception as e:
            logger.warning(f'DealPilot: ai.agent unavailable ({e}); using deterministic fallback')
            from web.catalog_data import DeterministicAI
            ai_service = DeterministicAI(config, catalog)
    ext['ai_service'] = ai_service

    # PayPal + checkout lane
    paypal_client = None
    if (getattr(config, 'ENABLE_MERCHANT_CHECKOUT', True) and
            getattr(config, 'PAYPAL_CLIENT_ID', '') and getattr(config, 'PAYPAL_CLIENT_SECRET', '')):
        try:
            from paypal_checkout.client import PayPalClient  # type: ignore
            paypal_client = PayPalClient(
                config.PAYPAL_CLIENT_ID,
                config.PAYPAL_CLIENT_SECRET,
                environment=getattr(config, 'PAYPAL_ENVIRONMENT', 'sandbox') or 'sandbox',
            )
            logger.info('DealPilot: PayPal sandbox client configured')
        except Exception as e:
            logger.error(f'DealPilot: PayPal client init failed ({e}); checkout lane disabled')
            paypal_client = None
    ext['paypal_client'] = paypal_client

    # Token getter for webhook verification: reuse the PayPal client when
    # available, otherwise mint a bare OAuth token via the shared httpx
    # helper (tests monkeypatch this).
    def _token_getter():
        client = ext.get('paypal_client')
        if client is not None and hasattr(client, 'get_access_token'):
            return client.get_access_token()
        from paypal_checkout.client import get_bearer_token  # type: ignore
        return get_bearer_token(
            config.PAYPAL_CLIENT_ID, config.PAYPAL_CLIENT_SECRET,
            environment=getattr(config, 'PAYPAL_ENVIRONMENT', 'sandbox') or 'sandbox',
        )
    ext['token_getter'] = _token_getter

    checkout_service = None
    # Payment-critical gate: checkout runs ONLY on durable storage. If storage
    # is in-memory (or missing) while PayPal is configured, refuse to build the
    # checkout service — /checkout/start will return 503 instead of recording
    # payment state in process memory.
    if not ext.get('storage_durable', False):
        if paypal_client is not None:
            logger.error(
                'DealPilot: PayPal is configured but storage is not durable - '
                'checkout lane disabled (set COMMERCE_DATABASE_URL to a '
                'persistent postgresql:// or sqlite:/// URL)'
            )
    elif ext['cart_service'] is not None and paypal_client is not None:
        try:
            from commerce.checkout_service import CheckoutService  # type: ignore
            checkout_service = CheckoutService(storage, ext['cart_service'], paypal_client, config)
            logger.info('DealPilot: commerce.checkout_service.CheckoutService loaded')
        except Exception as e:
            logger.error(f'DealPilot: CheckoutService unavailable ({e}); checkout lane disabled')
            checkout_service = None
    ext['checkout_service'] = checkout_service

    ext['rate_bucket'] = _RateBucket(limit_per_minute=20)
    from web.experimentation import configure_experiment
    ext['experiment_workflow'] = configure_experiment(config, storage)
    ext['services_built'] = True
    return ext


def _services():
    return current_app.extensions.get('dealpilot', {})


def _lane_unavailable(lane):
    return jsonify({'error': f'{lane} unavailable', 'detail': f'{lane} lane is not configured'}), 503


def _wants_json():
    accept = request.headers.get('Accept', '')
    return 'application/json' in accept or request.is_json


def _quote_to_vm(quote):
    """Normalize a quote (pydantic object, dataclass, or dict) to a view model."""
    if isinstance(quote, dict):
        quote = dict(quote)
    elif hasattr(quote, 'model_dump'):
        quote = quote.model_dump()
    return vm.quote_vm(quote)


# ---------------------------------------------------------------------------
# Webhook signature verification
# ---------------------------------------------------------------------------

def _cert_url_ok(cert_url):
    """SSRF guard: only https URLs on a *.paypal.com host are acceptable.
    We never fetch the cert ourselves - PayPal's verify endpoint does."""
    try:
        parsed = urlparse(str(cert_url))
    except Exception:
        return False
    if parsed.scheme != 'https':
        return False
    host = (parsed.hostname or '').lower()
    return host == 'paypal.com' or host.endswith('.paypal.com')


def _paypal_base(config):
    env = (getattr(config, 'PAYPAL_ENVIRONMENT', 'sandbox') or 'sandbox').lower()
    return PAYPAL_API_BASE.get(env, PAYPAL_API_BASE['sandbox'])


def _verify_webhook_signature(config, headers, raw_body):
    """Official PayPal verification: POST verify-webhook-signature with the
    transmission metadata. Returns True only on verification_status SUCCESS.
    Raises ValueError on unconfigured/garbage input (caller -> 400/503)."""
    webhook_id = getattr(config, 'PAYPAL_WEBHOOK_ID', '') or ''
    if not webhook_id:
        raise RuntimeError('PAYPAL_WEBHOOK_ID not configured')
    required = [
        'PAYPAL-TRANSMISSION-ID', 'PAYPAL-TRANSMISSION-TIME',
        'PAYPAL-TRANSMISSION-SIG', 'PAYPAL-CERT-URL', 'PAYPAL-AUTH-ALGO',
    ]
    missing = [h for h in required if not headers.get(h)]
    if missing:
        logger.info('PayPal webhook rejected: missing transmission headers')
        raise ValueError('missing signature headers')
    cert_url = headers.get('PAYPAL-CERT-URL', '')
    if not _cert_url_ok(cert_url):
        logger.warning('PayPal webhook rejected: cert_url failed SSRF guard')
        raise ValueError('cert_url rejected')

    token_getter = _services().get('token_getter')
    try:
        if token_getter is not None:
            token = token_getter()
        else:
            token = None
    except Exception as e:
        logger.error(f'PayPal webhook: token fetch failed: {e}')
        raise RuntimeError('webhook verification unavailable')

    if token is None:
        # Credentials absent: cannot verify - treat as unconfigured.
        raise RuntimeError('webhook verification unavailable (no PayPal credentials)')

    payload = {
        'auth_algo': headers.get('PAYPAL-AUTH-ALGO'),
        'cert_url': cert_url,
        'transmission_id': headers.get('PAYPAL-TRANSMISSION-ID'),
        'transmission_time': headers.get('PAYPAL-TRANSMISSION-TIME'),
        'transmission_sig': headers.get('PAYPAL-TRANSMISSION-SIG'),
        'webhook_id': webhook_id,
        'webhook_event': json.loads(raw_body.decode('utf-8')),
    }
    resp = httpx.post(
        f'{_paypal_base(config)}/v1/notifications/verify-webhook-signature',
        json=payload,
        headers={'Authorization': f'Bearer {token}'},
        timeout=15,
    )
    if resp.status_code != 200:
        logger.error(f'PayPal webhook verify HTTP {resp.status_code}')
        return False
    status = (resp.json() or {}).get('verification_status')
    return status == 'SUCCESS'


# ---------------------------------------------------------------------------
# Blueprint
# ---------------------------------------------------------------------------

def create_commerce_blueprint(config):
    bp = Blueprint('commerce', __name__)

    @bp.before_app_request
    def _ensure_services():
        _build_services(config)

    @bp.app_context_processor
    def _inject_template_globals():
        return {
            'csrf_token': csrf_token(),
            'demo_mode': bool(getattr(config, 'DEMO_MODE', False)),
            'merchant_name': MERCHANT_NAME,
            'merchant_demo_open': bool(getattr(config, 'DEMO_MODE', False) and not getattr(config, 'DASHBOARD_TOKEN', '')),
            'merchant_accounts_enabled': bool(getattr(config, 'ENABLE_MERCHANT_ACCOUNTS', False)),
            'ai_provider_configured': bool(getattr(config, 'AI_PROVIDER', '')),
            'affiliate_enabled': bool(getattr(config, 'ENABLE_EXTERNAL_AFFILIATE', False)),
            'platform_enabled': 'merchant_directory' in current_app.extensions,
        }

    # -- public pages ------------------------------------------------------

    @bp.route('/platform')
    def platform_info():
        return render_template('platform.html')

    @bp.route('/shop')
    def shop():
        svc = _services()
        catalog = svc.get('catalog')
        lang = request.args.get('lang', 'en')
        labels = vm.labels_for(lang)
        products = []
        if catalog is not None:
            try:
                products = [vm.product_card(p) for p in catalog.list_products()]
            except Exception as e:
                logger.error(f'/shop catalog error: {e}')
        return render_template(
            'shop.html', products=products, labels=labels, lang=lang,
            ai_enabled=svc.get('ai_service') is not None,
            checkout_enabled=svc.get('checkout_service') is not None,
            cart_enabled=bool(getattr(config, 'ENABLE_MERCHANT_CHECKOUT', True) and svc.get('cart_service')
                              and not getattr(config, 'ENABLE_PLATFORM', False)),
            affiliate_enabled=bool(getattr(config, 'ENABLE_EXTERNAL_AFFILIATE', False)),
        )

    @bp.route('/api/catalog')
    def api_catalog():
        catalog = _services().get('catalog')
        if catalog is None:
            return _lane_unavailable('catalog')
        try:
            return jsonify([vm.product_card(p) for p in catalog.list_products()])
        except Exception as e:
            logger.error(f'/api/catalog error: {e}')
            return _lane_unavailable('catalog')

    @bp.route('/api/csrf')
    def api_csrf():
        return jsonify({'csrf_token': csrf_token()})

    # -- AI recommend --------------------------------------------------------

    @bp.route('/api/ai/recommend', methods=['POST'])
    def ai_recommend():
        if not verify_csrf():
            return jsonify({'error': 'invalid or missing CSRF token'}), 403
        svc = _services()
        actor = ensure_actor()
        shared = current_app.extensions.get('shared_request_limits')
        if shared is not None and (
            not shared.allow('inference-global', 'all', limit=10, window=60)
            or not shared.allow('inference', actor, limit=5, window=60)
        ):
            return jsonify(error='AI request limit reached. Please try later.'), 429
        if not svc.get('rate_bucket', _RateBucket()).allow(actor + ':ai'):
            return jsonify({'error': 'rate limit exceeded'}), 429
        ai = svc.get('ai_service')
        if ai is None:
            return _lane_unavailable('ai')
        data = request.get_json(silent=True)
        if not isinstance(data, dict):
            return jsonify({'error': 'a JSON object is required'}), 400
        query = data.get('query')
        if not isinstance(query, str) or not query.strip():
            return jsonify({'error': 'query must be a non-empty string'}), 400
        if len(query) > 500:
            return jsonify({'error': 'query must be 500 characters or fewer'}), 400
        query = query.strip()
        locale = str(data.get('locale', request.args.get('lang', 'en')))[:8]
        budget = data.get('budget')
        if budget is not None:
            from decimal import Decimal, InvalidOperation
            try:
                if (isinstance(budget, bool) or not isinstance(budget, (int, float, str))
                        or len(str(budget)) > 32):
                    raise ValueError('invalid budget')
                budget = Decimal(str(budget))
                if (not budget.is_finite() or budget < 0 or budget > Decimal('1000000000')
                        or budget.as_tuple().exponent < -2):
                    raise ValueError('invalid budget')
            except (ValueError, InvalidOperation):
                return jsonify({'error': 'budget must be a finite nonnegative amount up to 1000000000 with at most two decimal places'}), 400
        try:
            if (not getattr(config, 'DEMO_MODE', False)
                    and not svc['catalog'].list_products()):
                return jsonify(error='No verified merchant catalog is published yet.'), 409
            rec = ai.recommend(query, locale=locale, budget_hint=budget, actor_id=actor)
        except Exception as e:
            logger.error(f'AI recommend failed: {e}')
            return jsonify({'error': 'recommendation unavailable'}), 503
        if hasattr(rec, 'model_dump'):
            rec = rec.model_dump()
        rec = dict(rec or {})
        fallback = bool(rec.get('fallback'))
        if fallback and getattr(config, 'ENABLE_PLATFORM', False):
            return jsonify(error='AI assistance is temporarily unavailable'), 503
        out = {
            'items': [
                {
                    'sku': str(i.get('sku', '')),
                    'reason': str(i.get('reason', '')),
                    'price': vm.money_str(i.get('price', '0')),
                    'currency': str(i.get('currency', 'USD')),
                }
                for i in (rec.get('items') or [])[:4]
            ],
            'tradeoffs': str(rec.get('tradeoffs', '')),
            'missing_info': [str(m) for m in (rec.get('missing_info') or [])],
            'cart_proposal': [
                {'sku': str(i.get('sku', '')), 'quantity': int(i.get('quantity', 1) or 1)}
                for i in (rec.get('cart_proposal') or [])
            ],
            'confidence': str(rec.get('confidence', 'low')),
            'provider': str(rec.get('provider', '')),
            'fallback': fallback,
        }
        if fallback:
            out['ai_disclaimer'] = 'deterministic ranking, not AI'
        from web.experimentation import recommendation_experiment
        recommendation_experiment(actor, out, svc.get('catalog'), budget)
        # Redacted agent session record (input hash only, no raw query).
        storage = svc.get('storage')
        if storage is not None and hasattr(storage, 'record_agent_session'):
            try:
                storage.record_agent_session(
                    actor_id=actor,
                    model=out['provider'],
                    input_hash=hashlib.sha256(query.encode()).hexdigest(),
                    output_redacted=json.dumps({'skus': [i['sku'] for i in out['items']]}),
                )
            except Exception as e:
                logger.debug(f'agent session record failed: {e}')
        return jsonify(out)

    @bp.route('/api/shop/experiment/exposure', methods=['POST'])
    def experiment_exposure():
        if not verify_csrf():
            return jsonify(error='invalid or missing CSRF token'), 403
        workflow = _services().get('experiment_workflow')
        if workflow is None:
            return jsonify(status='not_recorded')
        data = request.get_json(silent=True)
        if not isinstance(data, dict) or set(data) != {'token'}:
            return jsonify(error='An exposure token is required'), 400
        try:
            status = workflow.expose(current_actor_id(), data['token'])
        except Exception:
            return jsonify(status='delivery_unconfirmed'), 503
        return jsonify(status=status)

    @bp.route('/api/intelligence/telegraph', methods=['POST'])
    def telegraph_intelligence():
        """Persisted merchant authorization required; experimental spending defaults off."""
        if not getattr(config, 'ENABLE_TELEGRAPH', False):
            return jsonify({'error':'Telegraph spending is disabled'}), 503
        from web.merchant_identity import current_identity
        identity = current_identity()
        if not identity or identity['role'] not in ('owner','operator'):
            return jsonify({'error':'individual merchant authorization required'}), 403
        if not verify_csrf():
            return jsonify({'error': 'invalid or missing CSRF token'}), 403
        data = request.get_json(silent=True)
        if not isinstance(data, dict):
            return jsonify({'error': 'a JSON object is required'}), 400
        query = data.get('query')
        if not isinstance(query, str) or not query.strip() or len(query) > 500:
            return jsonify({'error': 'query must be a non-empty string of at most 500 characters'}), 400
        if not all(isinstance(data.get(k),str) and data[k] for k in ('authorization_id','workflow_id','idempotency_key')):
            return jsonify({'error':'persisted authorization and request identifiers required'}), 403
        budget = data.get('budget_usdc')
        if not isinstance(budget, str) or not budget.strip():
            return jsonify({'error': 'budget_usdc must be a decimal string'}), 400
        symbol = data.get('symbol')
        if symbol is not None and not isinstance(symbol, str):
            return jsonify({'error': 'symbol must be a string'}), 400
        svc = _services()
        catalog = svc.get('catalog')
        if catalog is None:
            return _lane_unavailable('catalog')
        from integrations.telegraph.errors import (
            AuthorizationDenied,
            AttemptRequiresReview,
            BudgetExceeded,
            InvalidQuote,
            InvalidResponse,
            PaymentRejected,
            PaymentRequired,
            ProviderTimeout,
            UnsupportedIntent,
        )
        from integrations.telegraph.workflow import build_workflow
        try:
            workflow = build_workflow(config, catalog)
            result = workflow.advise(
                query.strip(),
                actor_id=identity["user_id"],
                merchant_id=identity["organization_id"],
                authorization_id=data["authorization_id"],
                workflow_id=data["workflow_id"],
                idempotency_key=data["idempotency_key"],
                asset_budget=data.get("asset_budget"),
                budget_usdc=budget.strip(),
                symbol=symbol,
            )
        except AttemptRequiresReview as exc:
            return jsonify({'error': str(exc), 'attempt_id': exc.attempt_id,
                            'payment_status': exc.payment_status}), 202
        except AuthorizationDenied as exc:
            return jsonify({'error': str(exc)}), 403
        except BudgetExceeded as exc:
            return jsonify({'error': str(exc)}), 409
        except (UnsupportedIntent, InvalidQuote, ValueError) as exc:
            return jsonify({'error': str(exc)}), 422
        except PaymentRequired as exc:
            return jsonify({
                'error': 'payment required',
                'paid': False,
                'networks': [
                    item.get('network') for item in (exc.challenge.get('accepts') or [])
                    if isinstance(item, dict)
                ],
            }), 402
        except ProviderTimeout:
            return jsonify({'error': 'intelligence provider timed out', 'paid': False}), 504
        except (InvalidResponse, PaymentRejected) as exc:
            return jsonify({'error': str(exc), 'paid': False}), 502
        except Exception as exc:
            logger.error('Telegraph intelligence failed: %s', type(exc).__name__)
            return jsonify({'error': 'intelligence unavailable; check attempt status before retrying'}), 503
        return jsonify(result)

    # -- cart / quote -------------------------------------------------------

    @bp.route('/cart/quote', methods=['POST'])
    def cart_quote():
        if getattr(config, 'ENABLE_PLATFORM', False):
            return jsonify(error='Merchant quote isolation is not enabled yet'), 503
        if not getattr(config, 'ENABLE_MERCHANT_CHECKOUT', True):
            return jsonify({'error': 'merchant cart is disabled'}), 503
        if not verify_csrf():
            return jsonify({'error': 'invalid or missing CSRF token'}), 403
        svc = _services()
        cart = svc.get('cart_service')
        if cart is None:
            return _lane_unavailable('cart')
        actor = ensure_actor()
        data = request.get_json(silent=True)
        if not isinstance(data, dict):
            return jsonify({'error': 'a JSON object is required'}), 400
        items = data.get('items')
        if not isinstance(items, list) or not items or len(items) > 10:
            return jsonify({'error': 'items must contain between 1 and 10 entries'}), 400
        # Only sku+quantity are honored; any client-sent price is discarded.
        clean = []
        for it in items:
            if not isinstance(it, dict):
                return jsonify({'error': 'each item must be an object'}), 400
            try:
                sku = it.get('sku')
                quantity = it.get('quantity', 1)
                if not isinstance(sku, str) or not sku.strip():
                    raise ValueError('sku must be a non-empty string')
                if isinstance(quantity, bool):
                    raise ValueError('quantity must be an integer')
                if isinstance(quantity, int):
                    validated_quantity = quantity
                elif isinstance(quantity, str) and quantity.strip().isdecimal():
                    validated_quantity = int(quantity.strip())
                else:
                    raise ValueError('quantity must be an integer')
                clean.append({
                    'sku': sku.strip(),
                    'quantity': validated_quantity,
                })
            except (TypeError, ValueError):
                return jsonify({'error': 'each item needs a valid SKU and quantity'}), 400
        cart_errors = _cart_errors()
        if cart_errors != (ValueError,):
            try:
                from commerce.schemas import CartItem  # type: ignore
                cart_items = [CartItem(sku=i['sku'], quantity=i['quantity']) for i in clean]
            except Exception:
                return jsonify({'error': 'quantities must be integers between 1 and 10'}), 400
        else:
            if any(not 1 <= item['quantity'] <= 10 for item in clean):
                return jsonify({'error': 'quantities must be integers between 1 and 10'}), 400
            cart_items = clean
        try:
            quote = cart.create_quote(actor, cart_items)
        except cart_errors as e:
            return jsonify({'error': str(e)}), 400
        except Exception as e:
            logger.error(f'quote creation failed: {e}')
            return jsonify({'error': 'could not create quote'}), 500
        if hasattr(quote, 'model_dump'):
            quote_id = quote.model_dump().get('quote_id')
        elif isinstance(quote, dict):
            quote_id = quote.get('quote_id')
        else:
            quote_id = getattr(quote, 'quote_id', None)
        from web.experimentation import quote_conversion
        quote_conversion(actor, quote_id)
        if _wants_json():
            return jsonify({'quote_id': quote_id, 'redirect': url_for('commerce.cart', quote_id=quote_id)})
        return redirect(url_for('commerce.cart', quote_id=quote_id))

    @bp.route('/cart')
    def cart():
        svc = _services()
        cart_svc = svc.get('cart_service')
        quote_id = request.args.get('quote_id', '')
        quote = None
        error = None
        if quote_id and cart_svc is not None:
            try:
                actor = current_actor_id()
                raw = _quote_to_dict(svc['storage'], quote_id) if svc.get('storage') else None
                if raw is None:
                    raise _err('QuoteNotFound')(quote_id)
                if not hmac.compare_digest(str(raw.get('actor_id', '')), actor):
                    raise _err('QuoteNotFound')(quote_id)
                quote = _quote_to_vm(raw)
                # expiry check for display
                try:
                    cart_svc.validate_quote(quote_id, actor_id=actor)
                    quote['expired'] = False
                except _err('QuoteExpired'):
                    quote['expired'] = True
                except Exception:
                    quote['expired'] = False
            except _err('QuoteNotFound'):
                error = 'Quote not found.'
            except Exception as e:
                logger.error(f'/cart error: {e}')
                error = 'Could not load quote.'
        return render_template(
            'cart.html', quote=quote, error=error,
            checkout_enabled=svc.get('checkout_service') is not None,
            cart_enabled=bool(getattr(config, 'ENABLE_MERCHANT_CHECKOUT', True) and svc.get('cart_service')),
            labels=vm.labels_for(request.args.get('lang', 'en')),
            fulfillment=vm.FULFILLMENT_TEXT,
            message=request.args.get('message', ''),
        )

    # -- checkout ------------------------------------------------------------

    @bp.route('/checkout/start', methods=['POST'])
    def checkout_start():
        if getattr(config, 'ENABLE_PLATFORM', False):
            return jsonify(error='Merchant payment isolation is not enabled yet'), 503
        if not getattr(config, 'DEMO_MODE', False):
            return jsonify({'error': 'checkout unavailable until merchant inventory is isolated'}), 503
        if not getattr(config, 'ENABLE_MERCHANT_CHECKOUT', True):
            return jsonify({'error': 'merchant checkout is disabled'}), 503
        if not verify_csrf():
            return jsonify({'error': 'invalid or missing CSRF token'}), 403
        svc = _services()
        actor = ensure_actor()
        if not svc.get('rate_bucket', _RateBucket()).allow(actor + ':checkout'):
            return jsonify({'error': 'rate limit exceeded'}), 429
        checkout = svc.get('checkout_service')
        if checkout is None:
            # Never fake a checkout: PayPal creds/service missing -> 503.
            return jsonify({
                'error': 'checkout unavailable',
                'detail': 'PayPal sandbox is not configured on this server',
            }), 503
        data = request.get_json(silent=True)
        if not isinstance(data, dict):
            return jsonify({'error': 'a JSON object is required'}), 400
        quote_id = data.get('quote_id')
        if not isinstance(quote_id, str):
            return jsonify({'error': 'quote_id must be a string'}), 400
        if not quote_id:
            return jsonify({'error': 'quote_id required'}), 400
        try:
            result = checkout.start_checkout(actor, quote_id, buyer_id=actor)
        except _err('QuoteNotFound'):
            return jsonify({'error': 'quote not found'}), 404
        except _err('QuoteExpired'):
            return jsonify({'error': 'quote expired'}), 410
        except _err('QuoteStale'):
            return jsonify({'error': 'quote is stale; refresh your cart'}), 409
        except _err('QuoteNotOpen'):
            return jsonify({'error': 'quote is not open; create a new quote'}), 409
        except _err('AmbiguousCheckoutError'):
            attempt = svc['storage'].get_attempt(request_id=checkout._request_id(quote_id, actor))
            return jsonify({'error': 'Payment outcome needs review. Do not create another payment.',
                'status': 'REQUIRES_REVIEW', 'requires_review': True,
                'attempt_id': attempt.id if attempt else None,
                'order_url': url_for('commerce.order_status', attempt_id=attempt.id) if attempt else None}), 409
        except _err('CheckoutError') as e:
            logger.error('checkout_start failed: %s', type(e).__name__)
            return jsonify({
                'error': 'checkout failed',
                'detail': 'PayPal did not accept this checkout. No payment was captured.',
            }), 502
        except Exception as e:
            logger.error(f'checkout_start unexpected: {e}')
            return jsonify({'error': 'checkout failed'}), 500
        status = result.get('status')
        payload = dict(result)
        payload['order_url'] = url_for('commerce.order_status', attempt_id=result['attempt_id'])
        if status == 'PAID':
            return jsonify(payload), 200
        if status in {'FAILED', 'CANCELED', 'REQUIRES_REVIEW'}:
            payload['error'] = ('Payment needs merchant review; keep this order reference.'
                                if status == 'REQUIRES_REVIEW' else 'Checkout is closed. Create a new cart quote to try again.')
            return jsonify(payload), 409
        if not result.get('approve_url'):
            payload['detail'] = 'Approval is being recovered. View the order status before retrying.'
            return jsonify(payload), 202
        return jsonify(payload), 200

    @bp.route('/checkout')
    def checkout_page():
        return render_template('checkout.html', quote_id=request.args.get('quote_id', ''), checkout_enabled=_services().get('checkout_service') is not None)

    # -- PayPal return / cancel ----------------------------------------------

    @bp.route('/paypal/return')
    def paypal_return():
        svc = _services()
        token = request.args.get('token', '')  # PayPal order id
        if not token:
            return redirect(url_for('commerce.cart', message='Missing PayPal order token.'))
        storage = svc.get('storage')
        checkout = svc.get('checkout_service')
        attempt = _fetch_attempt(storage, token) if storage is not None else None
        if attempt is None or attempt.get('paypal_order_id') != token:
            logger.info(f'/paypal/return unknown token (no state change): {token[:8]}…')
            return redirect(url_for('commerce.cart', message='Unknown or expired PayPal order.'))
        attempt_id = attempt['attempt_id']
        if checkout is None:
            return redirect(url_for('commerce.order_status', attempt_id=attempt_id))
        buyer = current_actor_id()
        try:
            result = checkout.capture_after_approval(buyer, attempt_id, buyer_id=buyer)
        except _err('ForbiddenBuyer'):
            return redirect(url_for('commerce.cart', message='This order belongs to a different session.'))
        except _err('NotApproved'):
            return redirect(url_for('commerce.cart', message='Payment was not approved at PayPal.'))
        except _err('AmountMismatch'):
            logger.error(f'/paypal/return amount mismatch attempt={attempt_id}')
            return redirect(url_for('commerce.order_status', attempt_id=attempt_id))
        except Exception as e:
            logger.error(f'/paypal/return capture error: {e}')
            return redirect(url_for('commerce.order_status', attempt_id=attempt_id))
        status = str((result or {}).get('status', ''))
        if status == 'PAID':
            return redirect(url_for('commerce.order_status', attempt_id=attempt_id, receipt='1'))
        return redirect(url_for('commerce.order_status', attempt_id=attempt_id))

    @bp.route('/paypal/cancel')
    def paypal_cancel():
        svc = _services()
        storage = svc.get('storage')
        token = request.args.get('token', '')
        checkout = svc.get('checkout_service')
        actor = current_actor_id()
        if storage is not None and checkout is not None and token:
            try:
                attempt = _fetch_attempt(storage, token)
                if (
                    attempt
                    and attempt.get('paypal_order_id') == token
                    and hmac.compare_digest(str(attempt.get('buyer_id', '')), actor)
                ):
                    checkout.cancel_before_capture(actor, attempt['attempt_id'], token)
            except Exception:
                logger.warning('/paypal/cancel could not verify checkout state')
        return redirect(url_for('commerce.cart', message='You left checkout. Payment status may require review.'))

    # -- orders ----------------------------------------------------------------

    def _load_attempt(attempt_id):
        storage = _services().get('storage')
        if storage is None:
            return None, None
        attempt = _fetch_attempt(storage, str(attempt_id))
        capture = None
        if attempt is not None:
            capture = _fetch_capture(storage, attempt['attempt_id'])
            if capture is None:
                capture = attempt.get('capture')
        return attempt, capture

    def _is_original_owner(attempt):
        if is_merchant(config):
            return True
        owner = str(attempt.get('buyer_id', ''))
        return bool(owner) and hmac.compare_digest(owner, str(current_actor_id()))

    def _can_view(attempt):
        if _is_original_owner(attempt):
            return True
        sessions = current_app.extensions.get('shopper_sessions')
        claims = current_app.extensions.get('shopper_claims')
        if sessions is None or claims is None:
            return False
        from commerce.firebase_shopper_session import ShopperAuthenticationError
        from web.shopper_session import current_shopper
        try:
            shopper = current_shopper()
            return claims.has_access(int(attempt['attempt_id']), shopper)
        except (ShopperAuthenticationError, KeyError, TypeError, ValueError):
            return False

    @bp.route('/orders/<attempt_id>')
    def order_status(attempt_id):
        attempt, capture = _load_attempt(attempt_id)
        if attempt is None or not _can_view(attempt):
            if 'text/html' in request.headers.get('Accept', ''):
                return render_template('order_status.html', order=None, receipt=False, pending=False), 404
            return jsonify({'error': 'order not found'}), 404
        order = vm.order_vm(attempt, capture)
        storage = _services().get('storage')
        order['requires_review'] = bool(storage and hasattr(storage, 'has_payment_conflict') and storage.has_payment_conflict(attempt['attempt_id']))
        receipt = request.args.get('receipt') == '1' and order['status'] == 'PAID' and order['verified'] and not order['requires_review']
        return render_template('order_status.html', order=order, receipt=receipt, pending=False)

    @bp.route('/orders/<attempt_id>/status.json')
    def order_status_json(attempt_id):
        svc = _services()
        attempt, capture = _load_attempt(attempt_id)
        if attempt is None:
            return jsonify({'error': 'order not found'}), 404
        if not _can_view(attempt):
            return jsonify({'error': 'order not found'}), 404
        if _is_original_owner(attempt) and attempt.get('status') not in ('PAID', 'FAILED', 'CANCELED'):
            checkout = svc.get('checkout_service')
            if checkout is not None:
                try:
                    checkout.reconcile(attempt['attempt_id'])  # bounded self-heal
                    attempt, capture = _load_attempt(attempt_id)
                except Exception as e:
                    logger.warning(f'reconcile failed for {attempt_id}: {e}')
        payload = vm.order_vm(attempt, capture)
        payload['requires_review'] = bool(svc.get('storage') and hasattr(svc['storage'], 'has_payment_conflict') and svc['storage'].has_payment_conflict(attempt['attempt_id']))
        return jsonify(payload)

    # -- merchant dashboard -----------------------------------------------------

    @bp.route('/merchant/orders/<int:attempt_id>/recover', methods=['POST'])
    @require_merchant
    def merchant_recover_order(attempt_id):
        if not verify_csrf():
            return jsonify({'error': 'invalid or missing CSRF token'}), 403
        checkout = _services().get('checkout_service')
        if checkout is None:
            return jsonify({'error': 'checkout unavailable'}), 503
        data = request.get_json(silent=True) if request.is_json else request.form
        if not hasattr(data, 'get'):
            return jsonify({'error': 'an order ID is required'}), 400
        order_id = data.get('paypal_order_id')
        if not isinstance(order_id, str) or not order_id.isalnum() or len(order_id) > 64:
            return jsonify({'error': 'a valid PayPal order ID is required'}), 400
        try:
            result = checkout.recover_created_order(attempt_id, order_id)
        except Exception as exc:
            logger.warning('merchant recovery failed category=%s', type(exc).__name__)
            return jsonify({'error': 'Order could not be verified against the original quote and attempt.'}), 409
        if request.is_json:
            return jsonify(result)
        return redirect(url_for('commerce.merchant'))

    @bp.route('/merchant/login', methods=['GET', 'POST'])
    def merchant_login():
        if not getattr(config, 'DEMO_MODE', False):
            return jsonify({'error': 'legacy merchant login unavailable'}), 403
        if (getattr(config, 'DEMO_MODE', False) and not getattr(config, 'DASHBOARD_TOKEN', '')) or is_merchant(config):
            return redirect(url_for('commerce.merchant'))

        services = _services()
        rate_bucket = services.get('rate_bucket', _RateBucket())
        if request.method == 'POST':
            if not verify_csrf():
                return jsonify({'error': 'invalid or missing CSRF token'}), 403
            rate_key = f"merchant-login:{request.remote_addr or 'unknown'}"
            if not rate_bucket.allow(rate_key):
                return render_template(
                    'merchant_login.html',
                    error='Too many attempts. Wait a minute and try again.',
                    unavailable=False,
                ), 429

            expected = getattr(config, 'DASHBOARD_TOKEN', '') or ''
            provided = request.form.get('token', '')
            if expected and hmac.compare_digest(provided, expected):
                session[MERCHANT_SESSION_KEY] = (
                    int(time.time()) + MERCHANT_SESSION_TTL_SECONDS
                )
                session.permanent = True
                response = redirect(url_for('commerce.merchant'))
                response.headers['Cache-Control'] = 'no-store'
                return response
            response = current_app.make_response(render_template(
                'merchant_login.html',
                error='Sign-in failed. Check the merchant access token.',
                unavailable=not bool(expected),
            ))
            response.status_code = 401
            response.headers['Cache-Control'] = 'no-store'
            return response

        response = current_app.make_response(render_template(
            'merchant_login.html',
            error=None,
            unavailable=not bool(getattr(config, 'DASHBOARD_TOKEN', '')),
        ))
        response.headers['Cache-Control'] = 'no-store'
        return response

    @bp.route('/merchant/logout', methods=['POST'])
    def merchant_logout():
        if not verify_csrf():
            return jsonify({'error': 'invalid or missing CSRF token'}), 403
        session.pop(MERCHANT_SESSION_KEY, None)
        session.permanent = False
        return redirect(url_for('commerce.merchant_login'))

    @bp.route('/merchant')
    @require_merchant
    def merchant():
        svc = _services()
        storage = svc.get('storage')
        orders, raw_stats, sessions = [], {}, []
        if storage is not None:
            try:
                for row in storage.list_orders(limit=100):
                    d = _row_to_attempt_dict(row)
                    if d is None:
                        continue
                    capture = d.pop('capture', None) or _fetch_capture(storage, d.get('attempt_id'))
                    view = vm.order_vm(d, capture)
                    view['requires_review'] = hasattr(storage, 'has_payment_conflict') and storage.has_payment_conflict(d['attempt_id'])
                    view['recovery_needed'] = d.get('status') == 'REQUIRES_REVIEW' and not d.get('paypal_order_id')
                    orders.append(view)
            except Exception as e:
                logger.error(f'/merchant list_orders error: {e}')
            try:
                raw_stats = storage.funnel_stats() or {}
            except Exception as e:
                logger.error(f'/merchant funnel_stats error: {e}')
                raw_stats = {}
            try:
                if hasattr(storage, 'list_agent_sessions'):
                    for s in storage.list_agent_sessions(limit=20):
                        sessions.append({
                            'actor_id': str(s.get('actor_id', ''))[:8] + '…',
                            'model': str(s.get('model', '')),
                            'input_hash': str(s.get('input_hash', ''))[:12] + '…',
                            'created_at': vm.iso(s.get('created_at')),
                        })
            except Exception as e:
                logger.debug(f'/merchant agent sessions error: {e}')
        # Normalize funnel shapes (real storage vs offline storage).
        by_status = raw_stats.get('by_status') or raw_stats.get('attempts_by_status') or {}
        gmv = raw_stats.get('paid_gmv')
        if gmv is None:
            gmv = vm.money_str(raw_stats.get('verified_capture_total', '0'))
        abandoned = raw_stats.get('abandoned_carts')
        if abandoned is None:
            abandoned = by_status.get('AWAITING_BUYER_APPROVAL', 0) + by_status.get('ORDER_CREATED', 0)
        stats = {
            'by_status': by_status,
            'paid_gmv': gmv,
            'currency': raw_stats.get('currency', getattr(config, 'PAYPAL_CURRENCY', 'USD')),
            'abandoned_carts': abandoned,
        }
        response = current_app.make_response(render_template(
            'merchant.html', orders=orders, stats=stats, gmv=gmv,
            sessions=sessions, by_status_items=list(by_status.items()),
            fulfillment=vm.FULFILLMENT_TEXT,
            sandbox_note=vm.SANDBOX_RECEIPT_NOTE,
        ))
        response.headers['Cache-Control'] = 'no-store'
        return response

    # -- PayPal webhook ------------------------------------------------------------

    @bp.route('/webhooks/paypal', methods=['POST'])
    def paypal_webhook():
        svc = _services()
        webhook_id = getattr(config, 'PAYPAL_WEBHOOK_ID', '') or ''
        creds_ok = bool(
            (getattr(config, 'PAYPAL_CLIENT_ID', '') and getattr(config, 'PAYPAL_CLIENT_SECRET', ''))
            or svc.get('paypal_client') is not None
        )
        if not webhook_id or not creds_ok:
            return jsonify({'error': 'webhook not configured'}), 503
        raw_body = request.get_data(cache=True)
        try:
            event = json.loads(raw_body.decode('utf-8'))
        except Exception:
            return jsonify({'error': 'invalid JSON body'}), 400
        if not isinstance(event, dict):
            return jsonify({'error': 'JSON object required'}), 400
        event_id = event.get('id')
        event_type = event.get('event_type')
        if (not isinstance(event_id, str) or not event_id.strip() or len(event_id) > 128
                or not isinstance(event_type, str) or not event_type.strip() or len(event_type) > 64):
            return jsonify({'error': 'event id and type are required'}), 400
        # SSRF guard runs before any outbound call.
        try:
            ok = _verify_webhook_signature(config, request.headers, raw_body)
        except ValueError as e:
            logger.info(f'webhook rejected event={event_id} type={event_type}: {e}')
            return jsonify({'error': str(e)}), 400
        except RuntimeError as e:
            logger.error(f'webhook verification unavailable: {e}')
            return jsonify({'error': 'webhook verification unavailable'}), 503
        if not ok:
            logger.info(f'webhook bad signature event={event_id} type={event_type}')
            return jsonify({'error': 'signature verification failed'}), 400
        if event_type not in ALLOWED_WEBHOOK_EVENTS:
            logger.info(f'webhook ignored unknown type={event_type} id={event_id}')
            return jsonify({'ignored': True}), 200
        storage = svc.get('storage')
        if storage is None:
            return jsonify({'error': 'storage unavailable'}), 503
        try:
            is_new = storage.record_event(
                event_id,
                event_type=event_type,
                verification_result='SUCCESS',
                processing_state='RECEIVED',
                paypal_order_id=_webhook_order_id(event),
            )
        except Exception as exc:
            logger.error(
                'webhook event persistence failed category=%s',
                type(exc).__name__,
            )
            return jsonify({'error': 'webhook persistence unavailable'}), 503

        event_row = storage.get_event(event_id)
        if not is_new and event_row and event_row.processing_state == 'COMPLETED':
            return jsonify({'duplicate': True}), 200
        checkout = svc.get('checkout_service')
        processed = _process_webhook_event(storage, checkout, event_id)
        event_row = storage.get_event(event_id)
        if processed:
            return jsonify({'received': True, 'processing_state': 'COMPLETED'}), 200
        if event_row and event_row.processing_state == 'PROCESSING':
            return jsonify({'duplicate': True, 'processing_state': 'PROCESSING'}), 202
        return jsonify({
            'received': True,
            'processing_state': event_row.processing_state if event_row else 'RETRYABLE',
        }), 503

    return bp
