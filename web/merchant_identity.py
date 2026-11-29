"""Individual account endpoints; isolated from the legacy merchant demo."""
from functools import wraps
import time
import threading
from collections import deque

from flask import Blueprint, current_app, jsonify, redirect, render_template, request, session, url_for
from commerce.merchant_accounts import MerchantAccounts
from web.auth import csrf_token, verify_csrf


def current_identity():
    accounts = current_app.extensions.get('merchant_accounts')
    token = session.get('merchant_account_token')
    if accounts is None or not token:
        return None
    try:
        return accounts.resolve_session(token)
    except PermissionError:
        session.pop('merchant_account_token',None)
        return None


def register_identity(app, config):
    if not getattr(config,'ENABLE_MERCHANT_ACCOUNTS',False):
        return
    accounts = MerchantAccounts(config.COMMERCE_DATABASE_URL)
    app.extensions['merchant_accounts'] = accounts
    bp = Blueprint('merchant_identity',__name__)
    from commerce.merchant_catalog import MerchantCatalog
    catalog = MerchantCatalog(accounts)
    app.extensions['merchant_catalog'] = catalog
    failures = {}
    lock = threading.Lock()

    def allow_attempt(operation):
        # Process-local protection only; trusted shared ingress limits are still required.
        key = (operation, request.remote_addr or 'unknown')
        now = time.monotonic()
        with lock:
            for old in list(failures):
                if not failures[old] or failures[old][-1] < now - 300:
                    del failures[old]
            if len(failures) >= 10000 and key not in failures:
                return False
            attempts = failures.setdefault(key, deque(maxlen=10))
            if len(attempts) == 10 and attempts[0] > now - 300:
                return False
            attempts.append(now)
            return True

    def protected(roles):
        def decorator(fn):
            @wraps(fn)
            def wrapped(*args,**kwargs):
                identity = current_identity()
                if not identity or identity['role'] not in roles:
                    return jsonify(error='Individual merchant account required'),403
                return fn(identity,*args,**kwargs)
            return wrapped
        return decorator

    @bp.before_request
    def security():
        if request.method != 'GET' and not verify_csrf():
            return jsonify(error='invalid or missing CSRF token'),403
        if request.method != 'GET' and not isinstance(request.get_json(silent=True),dict):
            return jsonify(error='JSON object required'),400

    @bp.after_request
    def prevent_account_caching(response):
        response.headers['Cache-Control'] = 'no-store'
        response.headers['Referrer-Policy'] = 'no-referrer'
        return response

    @bp.errorhandler(ValueError)
    def invalid(_exc):
        return jsonify(error='Invalid request or expired invitation'),400

    @bp.errorhandler(PermissionError)
    def denied(_exc):
        return jsonify(error='Access denied'),403

    @bp.get('/merchant/account/sign-in')
    def sign_in_page():
        response = current_app.make_response(render_template('merchant_account_login.html'))
        response.headers['Cache-Control'] = 'no-store'
        return response

    @bp.get('/merchant/account/register')
    def register_page():
        response = current_app.make_response(render_template('merchant_account_register.html'))
        response.headers['Cache-Control'] = 'no-store'
        response.headers['Referrer-Policy'] = 'no-referrer'
        return response

    @bp.get('/merchant/account')
    def workspace():
        identity = current_identity()
        if identity is None:
            response = redirect(url_for('merchant_identity.sign_in_page'))
        else:
            products = catalog.export(session['merchant_account_token'])
            response = current_app.make_response(render_template(
                'merchant_workspace.html', identity=identity, products=products))
        response.headers['Cache-Control'] = 'no-store'
        return response

    @bp.get('/api/merchant/accounts/csrf')
    def account_csrf():
        response = jsonify(csrf_token=csrf_token())
        response.headers['Cache-Control'] = 'no-store'
        return response

    @bp.post('/api/merchant/accounts/login')
    def login():
        data=request.get_json()
        if not allow_attempt('login'):
            return jsonify(error='Try later'),429
        token=accounts.login(data.get('email'),data.get('password'),data.get('organization_id'))
        old=session.get('merchant_account_token')
        if old:
            accounts.revoke_session(old)
        session.clear()
        session['merchant_account_token']=token
        return jsonify(accounts.resolve_session(token))

    @bp.post('/api/merchant/accounts/logout')
    @protected({'owner','operator','viewer'})
    def logout(identity):
        accounts.revoke_session(session['merchant_account_token'])
        session.clear()
        return jsonify(revoked=True)

    @bp.get('/api/merchant/accounts/me')
    @protected({'owner','operator','viewer'})
    def me(identity):
        return jsonify(identity)

    @bp.post('/api/merchant/invitations')
    @protected({'owner'})
    def invite(identity):
        data=request.get_json()
        token=accounts.invite(session['merchant_account_token'],identity['organization_id'],
                              data.get('email'),data.get('role','viewer'))
        # Explicit owner action; no automatic mail or external delivery.
        return jsonify(invitation_token=token),201

    @bp.post('/api/merchant/invitations/revoke')
    @protected({'owner'})
    def revoke_invitation(identity):
        token=request.get_json().get('token')
        changed=accounts.revoke_invitation(session['merchant_account_token'],
                                           identity['organization_id'],token)
        return jsonify(revoked=changed)

    @bp.post('/api/merchant/invitations/accept')
    def accept():
        if not allow_attempt('accept'):
            return jsonify(error='Try later'),429
        data=request.get_json()
        return jsonify(accounts.accept_invitation(data.get('token'),data.get('password'))),201

    @bp.get('/api/merchant/catalog')
    @protected({'owner','operator','viewer'})
    def export_catalog(identity):
        return jsonify(products=catalog.export(session['merchant_account_token']))

    @bp.post('/api/merchant/catalog')
    @protected({'owner','operator'})
    def create_product(identity):
        product = catalog.create(session['merchant_account_token'], request.get_json().get('product'))
        return jsonify(product=product.model_dump(mode='json')), 201

    @bp.post('/api/merchant/catalog/import')
    @protected({'owner','operator'})
    def import_catalog(identity):
        products=catalog.upsert(session['merchant_account_token'],request.get_json().get('products'))
        return jsonify(products=[p.model_dump(mode='json') for p in products])

    @bp.post('/api/merchant/catalog/<sku>/stock')
    @protected({'owner','operator'})
    def adjust_stock(identity,sku):
        data=request.get_json()
        try:
            product=catalog.adjust_stock(session['merchant_account_token'],sku,data.get('delta'),
                                         data.get('reason'),expected_version=data.get('version'))
        except KeyError:
            return jsonify(error='Product not found'),404
        return jsonify(product.model_dump(mode='json'))

    @bp.get('/api/merchant/catalog/stock-events')
    @protected({'owner','operator','viewer'})
    def stock_events(identity):
        return jsonify(events=catalog.stock_events(session['merchant_account_token']))

    def ledger():
        from integrations.telegraph.ledger import SpendingLedger
        return SpendingLedger(config.TELEGRAPH_RECEIPT_DB)

    @bp.post('/api/intelligence/telegraph/authorizations')
    @protected({'owner'})
    def authorize(identity):
        from integrations.telegraph.policy import atomic_from_usdc
        data=request.get_json()
        identifier=ledger().authorize(actor=identity['user_id'],merchant=identity['organization_id'],
            workflow=data.get('workflow_id'),intent=data.get('intent'),network=data.get('network'),
            asset=data.get('asset'),recipient=data.get('recipient'),payer=data.get('payer'),
            expires=data.get('expires_at'),limit=atomic_from_usdc(data.get('aggregate_limit_usdc')))
        return jsonify(authorization_id=identifier,spending_enabled=False),201

    @bp.get('/api/intelligence/telegraph/authorizations/<identifier>')
    @protected({'owner','operator','viewer'})
    def authorization_status(identity,identifier):
        return jsonify(ledger().authorization(identifier,identity['user_id'],identity['organization_id']))

    @bp.post('/api/intelligence/telegraph/authorizations/<identifier>/revoke')
    @protected({'owner'})
    def revoke(identity,identifier):
        ledger().revoke(identifier,identity['user_id'],identity['organization_id'])
        return jsonify(revoked=True)

    @bp.get('/api/intelligence/telegraph/attempts/<identifier>')
    @protected({'owner','operator','viewer'})
    def status(identity,identifier):
        return jsonify(ledger().status(identifier,identity['user_id'],identity['organization_id']))

    from integrations.telegraph.errors import TelegraphError
    @bp.errorhandler(TelegraphError)
    def ledger_denied(_exc):
        return jsonify(error='Authorization or attempt unavailable'),403

    app.register_blueprint(bp)
