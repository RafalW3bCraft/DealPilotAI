"""Shopper session endpoints; registered only with an explicitly configured service.

These endpoints do not associate the shopper with guest orders or merchant roles.
Logout clears the local cookie; it does not revoke Firebase sessions on other devices.
"""
from flask import Blueprint, jsonify, request

from commerce.firebase_shopper_session import ShopperAuthenticationError
from web.auth import require_csrf

COOKIE_NAME = 'shopper_session'


def register_shopper_session(app, sessions):
    if sessions is None:
        raise ValueError('Shopper session verifier is required')
    bp = Blueprint('shopper_session', __name__)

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

    app.register_blueprint(bp)
