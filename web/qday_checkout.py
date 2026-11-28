"""Opt-in QDay Testnet browser boundary; never enabled by account setup alone."""
import hashlib
import re

from flask import Blueprint, abort, current_app, g, jsonify, redirect, render_template, request, session, url_for
from sqlalchemy import select

from commerce.tenant_reservations import tenant_orders
from integrations.aevum.errors import ChainMismatch, PaymentUnverified
from integrations.aevum.rpc import ReadBudget
from web.platform_auth import protect_json_write, verified_account
from web.security_headers import platform_headers


def register_qday_checkout(app, service, rpc):
    """Trusted startup only, after explicit schema/policy/merchant configuration.

    The caller must inject an allowlisted bounded read-only RPC, never a URL or
    observation selected by a browser. This function performs no migration,
    policy publication, signing, broadcasting or financial activation by itself.
    """
    if (app.extensions.get('merchant_directory') is not service.directory
            or app.extensions.get('tenant_reservations') is not service.reservations
            or 'shopper_sessions' not in app.extensions):
        raise ValueError('QDay requires the platform catalog, sessions and quote authority')
    app.extensions['qday_orders'] = service
    @app.context_processor
    def qday_enabled():
        return {'qday_checkout_enabled': True, 'qday_quote_supported': service.quote_supported}

    bp = Blueprint('qday_checkout', __name__)
    bp.before_request(protect_json_write)

    @bp.after_request
    def private(response):
        response.headers['Cache-Control'] = 'no-store'
        return platform_headers(response)

    @bp.errorhandler(PermissionError)
    def denied(_):
        return jsonify(error='Access denied'), 403

    @bp.errorhandler(ValueError)
    def invalid(_):
        return jsonify(error='Invalid values or stale checkout. Reload and review the terms.'), 400

    @bp.errorhandler(PaymentUnverified)
    @bp.errorhandler(ChainMismatch)
    def unverified(_):
        return jsonify(error='Wallet or payment evidence is unavailable, expired or changed. '
                             'No new settlement was recorded; review your order before retrying.'), 409

    @bp.errorhandler(429)
    def limited(_):
        response = jsonify(error='Verification limit reached. Wait before trying again; no payment success is assumed.')
        response.status_code = 429
        response.headers['Retry-After'] = '60'
        return response

    def network_read():
        limits = current_app.extensions['shared_request_limits']
        if (not limits.allow('qday-provider-global', 'all', limit=30, window=60)
                or not limits.allow('qday-provider-actor', g.platform_actor, limit=10, window=60)):
            abort(429)
        return ReadBudget(rpc)

    def payload(*keys):
        data = request.get_json(silent=True)
        if not isinstance(data, dict) or set(data) != set(keys):
            raise ValueError('Exact request fields required')
        return data

    def session_hash():
        token = getattr(session, 'token', None)
        if not isinstance(token, str) or re.fullmatch('[a-f0-9]{64}', token) is None:
            raise PermissionError('Current database session required')
        return hashlib.sha256(token.encode('ascii')).hexdigest()

    @bp.get('/qday/orders')
    @verified_account
    def order_list():
        return render_template('qday_orders.html', orders=service.fulfillment_orders(g.platform_actor))

    @bp.post('/api/qday/orders/<identifier>/fulfillment')
    @verified_account
    def fulfillment(identifier):
        data = payload('state', 'version', 'reason')
        return jsonify(service.fulfill(g.platform_actor, identifier, data['state'], data['version'], data['reason']))

    @bp.get('/qday/quotes/<identifier>')
    @verified_account
    def quote_page(identifier):
        with service.engine.connect() as conn:
            quote = service.reservations._row(conn, identifier)
            if quote['shopper_actor'] != g.platform_actor:
                raise PermissionError('Buyer quote required')
            existing = conn.execute(select(tenant_orders).where(tenant_orders.c.quote_id == identifier)).mappings().first()
            if existing is not None:
                if existing['provider'] != 'qday_testnet':
                    raise ValueError('Quote belongs to another payment workflow')
                return redirect(url_for('qday_checkout.order_page', identifier=existing['id']))
        # Verify current availability/scope without creating any wallet proof.
        service.preview(g.platform_actor, identifier)
        return render_template('qday_checkout.html', quote=service.reservations.get(g.platform_actor, identifier),
            order=None, wallet_origin=service.proofs.proofs.origin)

    @bp.get('/qday/orders/<identifier>')
    @verified_account
    def order_page(identifier):
        return render_template('qday_checkout.html', quote=None, order=service.get(g.platform_actor, identifier),
                               wallet_origin=service.proofs.proofs.origin)

    @bp.get('/api/qday/orders/<identifier>')
    @verified_account
    def order_read(identifier):
        return jsonify(service.get(g.platform_actor, identifier))

    @bp.post('/api/qday/quotes/<identifier>/wallet')
    @verified_account
    def challenge(identifier):
        data = payload('address')
        service.preview(g.platform_actor, identifier, payer=data['address'])
        return jsonify(service.proofs.issue(g.platform_actor, session_hash(), identifier, data['address'])), 201

    @bp.post('/api/qday/quotes/<identifier>/proof')
    @verified_account
    def proof(identifier):
        data = payload('proof_id', 'signature')
        return jsonify(service.proofs.verify(g.platform_actor, session_hash(), identifier,
            data['proof_id'], data['signature'], network_read()))

    @bp.post('/api/qday/quotes/<identifier>/order')
    @verified_account
    def prepare(identifier):
        data = payload('proof_id')
        return jsonify(service.prepare(g.platform_actor, session_hash(), identifier, data['proof_id'])), 201

    @bp.post('/api/qday/orders/<identifier>/authorize')
    @verified_account
    def authorize(identifier):
        data = payload('consent', 'consent_digest')
        if data['consent'] is not True:
            raise ValueError('Explicit buyer consent required')
        return jsonify(service.authorize(g.platform_actor, session_hash(), identifier, data['consent_digest']))

    @bp.post('/api/qday/orders/<identifier>/reconcile')
    @verified_account
    def reconcile(identifier):
        data = payload('tx_hash')
        return jsonify(service.reconcile(g.platform_actor, identifier, data['tx_hash'], network_read()))

    @bp.post('/api/qday/orders/<identifier>/cancel')
    @verified_account
    def cancel(identifier):
        payload()
        return jsonify(service.cancel_prepared(g.platform_actor, identifier))

    app.register_blueprint(bp)
