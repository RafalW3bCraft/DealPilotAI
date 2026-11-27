"""Shared verified-principal and write protections for platform blueprints."""
from functools import wraps

from flask import current_app, g, jsonify, redirect, request, session

from commerce.firebase_shopper_session import ShopperAuthenticationError
from web.auth import verify_csrf
from web.shopper_session import current_shopper


def optional_actor():
    try:
        return current_shopper()
    except ShopperAuthenticationError:
        return None


def verified_account(fn):
    @wraps(fn)
    def wrapped(*args, **kwargs):
        actor = optional_actor()
        if actor is None:
            if request.method == 'GET' and not request.path.startswith('/api/'):
                return redirect('/shopper/account')
            return jsonify(error='Sign in with a verified account'), 401
        if request.method in {'POST', 'PUT', 'PATCH', 'DELETE'}:
            # A new browser cookie must not reset an account's shared write budget.
            # Only the server-verified identity may select this quota bucket.
            if not current_app.extensions['shared_request_limits'].allow(
                    'verified-account-write', actor, limit=30, window=60):
                response = jsonify(error='Too many requests. Please try later.')
                response.headers['Retry-After'] = '60'
                return response, 429
        g.platform_actor = actor
        return fn(*args, **kwargs)
    return wrapped


def protect_json_write():
    if request.method not in {'POST', 'PUT', 'PATCH', 'DELETE'}:
        return None
    if request.content_length is not None and request.content_length > 1024 * 1024:
        return jsonify(error='Request is too large'), 413
    if not verify_csrf():
        return jsonify(error='Invalid session token. Reload and try again.'), 403
    if not isinstance(request.get_json(silent=True), dict):
        return jsonify(error='A JSON object is required'), 400
    if not current_app.extensions['shared_request_limits'].allow(
        'platform-write', session.token or 'missing', limit=30, window=60):
        return jsonify(error='Too many requests. Please try later.'), 429
