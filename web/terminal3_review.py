"""Optional buyer review of site consent. No provider credential, dispatch or payment route."""
from datetime import datetime, timezone
import hashlib
import hmac
import os
import re

from flask import Blueprint, current_app, g, jsonify, render_template, request, session
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError

from commerce.terminal3_consent import QuoteConsents, verify_consent_schema
from web.platform_auth import protect_json_write, verified_account
from web.security_headers import platform_headers


def _fingerprint(agent):
    return hashlib.sha256(agent.encode('ascii')).hexdigest()[:16]


def _review_key(terms):
    # Binds what was shown, including agent rotation and a shortened hold.
    # This is a stale-page check only. Authentication, CSRF and owner checks remain mandatory.
    return _bind_session('review', terms['quote']['commitment'], terms['agent_did'], terms['valid_until_secs'])


def _bind_session(purpose, commitment, agent, expiry):
    if not session.token:
        raise PermissionError('An active browser session is required')
    # The quote commitment includes the buyer and tenant. Do not disclose the session token.
    message = '|'.join(('terminal3-v1', purpose, session.token, commitment, agent, str(expiry))).encode('ascii')
    key = current_app.secret_key
    return hmac.new(key.encode() if isinstance(key, str) else key, message, hashlib.sha256).hexdigest()


def owner_login_binding(quote_id):
    """Internal callback for a live request. Never trust a redirect's actor or consent.

    Verify the buyer on each side of the redirect, including an in-flight
    logout. This digest is neither an identity proof nor a grant.
    """
    from web.shopper_session import current_shopper
    actor = current_shopper()
    gate = current_app.extensions['t3_quote_review']
    receipt = gate.check(actor, quote_id)
    loaded = current_app.extensions['browser_session_store'].load(session.token)
    if not loaded or loaded[1] != session.version:
        raise PermissionError('Browser session changed')
    return _bind_session('owner-login', receipt['commitment'], receipt['agent_did'], receipt['expires_at'])


def _utc(seconds):
    return datetime.fromtimestamp(seconds, timezone.utc).strftime('%d %b %Y, %H:%M:%S UTC')


def _recorded_quotes(gate, actor, ids):
    with gate.reservations.engine.connect() as conn:
        return conn.scalars(text('SELECT quote_id FROM terminal3_quote_consents '
            'WHERE shopper_actor=:actor AND quote_id=ANY(:ids)'), dict(actor=actor, ids=ids)).all()


def review_links(app, actor, quotes):
    """Optional history must never obstruct cancellations or checkout recovery."""
    gate = app.extensions.get('t3_quote_review')
    if gate is None or not quotes:
        return {}
    held = {q['id'] for q in quotes if q['can_prepare']}
    try:
        recorded = _recorded_quotes(gate, actor, [q['id'] for q in quotes])
    except SQLAlchemyError:
        return dict(private_reviews=held, review_history_unavailable=True)
    return dict(private_reviews=set(recorded) | held)


def configure_review(app, config, reservations):
    if os.environ.get('ENABLE_T3_QUOTE_REVIEW', 'false').lower() != 'true':
        return
    if (not config.PLATFORM_SCHEMA_MANAGED or getattr(config, 'REACTIVE_SAMPLE_PROFILE', False)
            or 'shopper_sessions' not in app.extensions):
        raise ValueError('Private quote review requires a managed platform and verified accounts')
    gate = QuoteConsents(reservations, agent_did=os.environ.get('T3_REVIEW_AGENT_DID', ''))
    verify_consent_schema(reservations.engine)
    app.extensions['t3_quote_review'] = gate
    bp = Blueprint('t3_review', __name__)
    bp.before_request(protect_json_write)

    @bp.after_request
    def private(response):
        response.headers['Cache-Control'] = 'no-store'
        return platform_headers(response)

    @bp.errorhandler(PermissionError)
    def denied(_):
        return jsonify(error='This quote is unavailable for your account.'), 403

    @bp.errorhandler(ValueError)
    def stale(_):
        return jsonify(error='This review has changed. Reload the quote before continuing.'), 409

    @bp.errorhandler(SQLAlchemyError)
    def unavailable(_):
        return jsonify(error='Consent storage is unavailable. Reload to check before trying again.'), 503

    @bp.get('/reservations/<identifier>/private-budget')
    @verified_account
    def review(identifier):
        state = gate.review(g.platform_actor, identifier)
        terms, receipt = state['terms'], state['receipt']
        agent = receipt['agent_did'] if receipt else gate.agent_did
        return render_template('terminal3_review.html', quote=state['quote'], state=state['state'],
            review_key=_review_key(terms) if terms and not receipt else None,
            agent=_fingerprint(agent), expires=_utc(state['expires_at']),
            recorded=_utc(receipt['consented_at']) if receipt else None,
            withdrawn=_utc(receipt['revoked_at']) if receipt and receipt['revoked_at'] is not None else None)

    @bp.post('/api/goods/quotes/<identifier>/private-budget/confirm')
    @verified_account
    def confirm(identifier):
        data = request.get_json()
        if (set(data) != {'review', 'consent'} or data['consent'] is not True
                or not isinstance(data['review'], str) or not re.fullmatch('[a-f0-9]{64}', data['review'])):
            return jsonify(error='Review this quote and explicitly approve the comparison.'), 400
        terms = gate.preview(g.platform_actor, identifier)
        if not hmac.compare_digest(data['review'], _review_key(terms)):
            raise ValueError('Review changed')
        gate.confirm(g.platform_actor, identifier, commitment=terms['quote']['commitment'],
                     expected_agent=terms['agent_did'], expected_expiry=terms['valid_until_secs'], consent=True)
        return jsonify(consent='recorded', invocation_authorized=False)

    @bp.post('/api/goods/quotes/<identifier>/private-budget/withdraw')
    @verified_account
    def withdraw(identifier):
        if request.get_json():
            return jsonify(error='Withdrawal requires only the quote reference.'), 400
        gate.revoke(g.platform_actor, identifier)
        return jsonify(consent='withdrawn', invocation_authorized=False)

    app.register_blueprint(bp)
