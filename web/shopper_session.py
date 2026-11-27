"""Shopper session endpoints; registered only with an explicitly configured service.

An optional claim endpoint grants order read access only with explicit consent.
Logout clears the local cookie; it does not revoke Firebase sessions on other devices.
"""
from flask import Blueprint, jsonify, render_template, request, session

from commerce.firebase_shopper_session import ShopperAuthenticationError
from web.auth import ACTOR_SESSION_KEY, require_csrf

COOKIE_NAME = 'shopper_session'


def register_shopper_session(app, sessions, claims=None, web_config=None):
    if sessions is None:
        raise ValueError('Shopper session verifier is required')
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
        return response

    @bp.post('/api/shopper/session')
    @require_csrf
    def sign_in():
        data = request.get_json(silent=True)
        if not isinstance(data, dict) or set(data) != {'id_token'}:
            return jsonify(error='Invalid request'), 400
        try:
            cookie = sessions.create_session(data['id_token'])
        except ShopperAuthenticationError:
            return jsonify(error='Authentication unavailable'), 401
        response = jsonify(authenticated=True)
        response.set_cookie(COOKIE_NAME, cookie, max_age=3600, secure=True,
                            httponly=True, samesite='Lax', path='/')
        return response

    @bp.get('/api/shopper/session')
    def current():
        try:
            sessions.resolve_session(request.cookies.get(COOKIE_NAME))
        except ShopperAuthenticationError:
            return jsonify(authenticated=False), 401
        return jsonify(authenticated=True)

    @bp.post('/api/shopper/logout')
    @require_csrf
    def logout():
        response = jsonify(authenticated=False)
        response.delete_cookie(COOKIE_NAME, secure=True, httponly=True, samesite='Lax', path='/')
        return response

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
                shopper = sessions.resolve_session(request.cookies.get(COOKIE_NAME))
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
