"""Shopper session endpoints; registered only with an explicitly configured service.

An optional claim endpoint grants order read access only with explicit consent.
Logout clears the local cookie; it does not revoke Firebase sessions on other devices.
"""
from flask import Blueprint, current_app, jsonify, render_template, request, session

from commerce.firebase_shopper_session import ShopperAuthenticationError
from web.auth import ACTOR_SESSION_KEY, csrf_token, require_csrf
from web.server_session import DatabaseSessionInterface
from web.security_headers import platform_headers

FIREBASE_SESSION_KEY = 'firebase_session'


def current_shopper():
    verifier = current_app.extensions.get('shopper_sessions')
    if verifier is None:
        raise ShopperAuthenticationError('Authentication unavailable')
    return verifier.resolve_session(session.get(FIREBASE_SESSION_KEY))


def register_shopper_session(app, sessions, claims=None, web_config=None):
    if sessions is None:
        raise ValueError('Shopper session verifier is required')
    if not isinstance(app.session_interface, DatabaseSessionInterface):
        raise ValueError('Shopper authentication requires database browser sessions')
    app.extensions['shopper_sessions'] = sessions
    bp = Blueprint('shopper_session', __name__)

    if web_config is not None:
        required = {'apiKey', 'authDomain', 'projectId', 'appId'}
        if (not isinstance(web_config, dict) or set(web_config) != required
                or any(not isinstance(web_config[key], str) or not web_config[key] for key in required)
                or (getattr(sessions, 'project_id', web_config['projectId']) != web_config['projectId'])):
            raise ValueError('Invalid Firebase web configuration')

        @bp.get('/shopper/account')
        def account_page():
            return render_template('shopper_account.html', firebase=web_config)

    @bp.after_request
    def no_cache(response):
        response.headers['Cache-Control'] = 'no-store'
        response.headers['Referrer-Policy'] = 'no-referrer'
        return platform_headers(response)

    @bp.post('/api/shopper/session')
    @require_csrf
    def sign_in():
        limits = current_app.extensions['shared_request_limits']
        if (not limits.allow('account-exchange-global', 'all', limit=60, window=300)
                or not limits.allow('account-exchange', session.token or 'missing', limit=10, window=300)):
            return jsonify(error='Too many attempts. Please try later.'), 429
        data = request.get_json(silent=True)
        if not isinstance(data, dict) or set(data) != {'id_token'}:
            return jsonify(error='Invalid request'), 400
        try:
            cookie = sessions.create_session(data['id_token'])
        except ShopperAuthenticationError:
            return jsonify(error='Authentication unavailable'), 401
        guest = session.get(ACTOR_SESSION_KEY)
        app.session_interface.regenerate(session)
        session.clear()
        if guest:
            session[ACTOR_SESSION_KEY] = guest
        session[FIREBASE_SESSION_KEY] = cookie
        csrf_token()
        return jsonify(authenticated=True)

    @bp.get('/api/shopper/session')
    def current():
        try:
            current_shopper()
        except ShopperAuthenticationError:
            return jsonify(authenticated=False), 401
        return jsonify(authenticated=True)

    @bp.post('/api/shopper/logout')
    @require_csrf
    def logout():
        app.session_interface.regenerate(session)
        session.clear()
        return jsonify(authenticated=False)

    if claims is not None:
        app.extensions['shopper_sessions'] = sessions
        app.extensions['shopper_claims'] = claims
        @bp.post('/api/shopper/claim-order')
        @require_csrf
        def claim_order():
            data = request.get_json(silent=True)
            if (not isinstance(data, dict) or set(data) != {'attempt_id', 'consent'}
                    or data['consent'] is not True or type(data['attempt_id']) is not int
                    or data['attempt_id'] < 1):
                return jsonify(error='Invalid request'), 400
            try:
                shopper = current_shopper()
            except ShopperAuthenticationError:
                return jsonify(error='Authentication unavailable'), 401
            guest = session.get(ACTOR_SESSION_KEY)
            if not guest:
                return jsonify(error='Order unavailable'), 404
            try:
                created = claims.claim(data['attempt_id'], guest, shopper)
            except (PermissionError, ValueError):
                return jsonify(error='Order unavailable'), 404
            return jsonify(claimed=created)

    app.register_blueprint(bp)
