"""Explicit local-only wallet review; no preparation, activation or receipt claims."""
from ipaddress import ip_address
from urllib.parse import urlsplit

from flask import Blueprint, g, jsonify, render_template, request

from integrations.reactive.wallet_journal import WalletJournal
from web.platform_auth import protect_json_write, verified_account
from web.security_headers import platform_headers


def register_reactive_wallet(app, journal, *, authorize_actor=None):
    """Opt-in only for the isolated loopback profile with existing verified sessions.

    authorize_actor is trusted application configuration, never request data. The
    default requires the current platform owner. No endpoint approves preflight,
    accepts a plan, confirms receipts, receives keys or broadcasts transactions.
    """
    if (app.config.get('REACTIVE_PRIVATE_PROFILE') is not True
            or 'shopper_sessions' not in app.extensions or not isinstance(journal,WalletJournal)
            or (authorize_actor is not None and not callable(authorize_actor))):
        raise ValueError('Explicit isolated private account profile required')
    bp = Blueprint('reactive_wallet',__name__)

    @bp.before_request
    def private_origin():
        if any(name in request.headers for name in ('Forwarded','X-Forwarded-For','X-Forwarded-Host','X-Forwarded-Proto')):
            return jsonify(error='Proxy forwarding is not accepted by this private interface'),403
        try:
            if not ip_address(request.remote_addr or '').is_loopback:
                return jsonify(error='Private loopback operator interface only'),403
        except ValueError:
            return jsonify(error='Private loopback operator interface only'),403
        if urlsplit(request.host_url).hostname not in {'127.0.0.1','localhost','::1'}:
            return jsonify(error='Private loopback operator interface only'),403
        if request.method=='POST' and request.headers.get('Origin') not in (None,request.host_url.rstrip('/')):
            return jsonify(error='Same-origin operator request required'),403
        return protect_json_write()

    @bp.after_request
    def private_headers(response):
        response.headers['Cache-Control']='no-store'
        return platform_headers(response)

    @bp.errorhandler(PermissionError)
    def denied(_):return jsonify(error='Wallet plan or authority unavailable'),403

    @bp.errorhandler(ValueError)
    def invalid(_):return jsonify(error='Invalid or conflicting wallet review values'),400

    @bp.errorhandler(RuntimeError)
    def unavailable(_):return jsonify(error='Private wallet journal unavailable; do not resend'),503

    def authorized():
        if authorize_actor is not None:
            allowed=authorize_actor(g.platform_actor)
        else:
            directory=app.extensions.get('merchant_directory')
            allowed=directory is not None and directory.is_platform_owner(g.platform_actor)
        if allowed is not True:
            raise PermissionError('Current operator authority required')

    @bp.get('/workspace/reactive/wallet/<identifier>')
    @verified_account
    def page(identifier):
        authorized()
        state=journal.get(g.platform_actor,identifier)
        return render_template('reactive_wallet.html',wallet=state)

    @bp.get('/api/workspace/reactive/wallet/<identifier>')
    @verified_account
    def status(identifier):
        authorized()
        return jsonify(journal.get(g.platform_actor,identifier))

    @bp.post('/api/workspace/reactive/wallet/<identifier>/begin')
    @verified_account
    def begin(identifier):
        authorized()
        values=request.get_json()
        if set(values)!={'step'}:raise ValueError('Exact intent required')
        tx=journal.begin(g.platform_actor,identifier,values['step'])
        return jsonify(transaction=tx,observation='UNKNOWN',no_automatic_resend=True)

    @bp.post('/api/workspace/reactive/wallet/<identifier>/submitted')
    @verified_account
    def submitted(identifier):
        authorized()
        values=request.get_json()
        if set(values)!={'step','tx_hash'}:raise ValueError('Exact reference required')
        journal.report_submission(g.platform_actor,identifier,values['step'],values['tx_hash'])
        return jsonify(state='SUBMITTED_UNVERIFIED',independently_verified=False)

    @bp.post('/api/workspace/reactive/wallet/<identifier>/lock')
    @verified_account
    def lock(identifier):
        authorized()
        values=request.get_json()
        if set(values)!={'reason'}:raise ValueError('Exact reason required')
        journal.lock(g.platform_actor,identifier,values['reason'])
        return jsonify(state='LOCKED',automatic_resend=False)

    app.register_blueprint(bp)
    app.extensions['reactive_wallet_journal']=journal
