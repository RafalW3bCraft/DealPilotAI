"""Verified account assistance. All financial execution remains in existing flows."""
from flask import Blueprint, current_app, g, jsonify, render_template, request

from commerce.order_assistance import MerchantSupportUnavailable, OrderAssistance
from integrations.aevum.errors import PaymentUnverified
from web.platform_auth import protect_json_write, verified_account
from web.security_headers import platform_headers

_TOPICS = {
    'account': 'Sign in with your verified email account. Password recovery and logout are available on the account page.',
    'checkout': 'Review the merchant quote and stock hold. Continue on the secure order page; payment requires your explicit provider or wallet approval.',
    'payment': 'Recorded status is not a fresh provider check. Open the order page to verify payment; the assistant cannot declare settlement.',
    'cancel': 'Only eligible unpaid, unsent work may be canceled. Dispatched or uncertain payments need reconciliation and merchant review.',
    'return': 'Returns require a delivered paid order and merchant review. Sending a request does not return goods or move funds.',
    'refund': 'A refund request is sent to the merchant for review. Refund settlement is not executed by this assistant.',
    'services': 'Service requests follow requested, accepted, in progress, delivered and completed states. Payment is tracked separately.',
}


def register_order_assistance(app):
    required = {'merchant_directory', 'tenant_orders', 'tenant_reservations', 'service_requests', 'support_messages'}
    if not required <= app.extensions.keys() or 'order_assistance' in app.blueprints:
        raise ValueError('Account assistance requires existing protected platform services')
    bp = Blueprint('order_assistance', __name__)
    bp.before_request(protect_json_write)

    def tools():
        services = current_app.extensions
        return OrderAssistance(services['tenant_reservations'], services['tenant_orders'],
                               services['service_requests'], services['support_messages'],
                               qday=services.get('qday_orders'))

    @bp.after_request
    def private(response):
        response.headers.update({'Cache-Control': 'no-store', 'Referrer-Policy': 'no-referrer'})
        return platform_headers(response)

    @bp.errorhandler(PermissionError)
    def denied(_):
        return jsonify(error='Record unavailable or access denied'), 403

    @bp.errorhandler(ValueError)
    def invalid(_):
        return jsonify(error='Action unavailable or record changed. Review its current state and try again.'), 400

    @bp.errorhandler(MerchantSupportUnavailable)
    def support_unavailable(_):
        return jsonify(error='Merchant support is unavailable. Use an existing conversation or contact the platform operator. No request was sent.',
                       support_url='/messenger'), 503

    @bp.errorhandler(PaymentUnverified)
    def payment_review(_):
        return jsonify(error='This payment record requires review. Open the order page or contact merchant support. No payment or refund was executed.'), 409

    @bp.get('/assistant')
    @verified_account
    def index():
        return render_template('order_assistance.html')

    @bp.post('/api/assistant/help')
    @verified_account
    def help_account():
        data = request.get_json()
        if set(data) not in ({'topic'}, {'topic', 'kind', 'id'}) or not isinstance(data['topic'], str):
            raise ValueError('Invalid fields')
        topic = data['topic']
        if topic == 'overview' and set(data) == {'topic'}:
            return jsonify(tools().overview(g.platform_actor))
        if topic not in _TOPICS:
            raise ValueError('Unsupported topic')
        result = (tools().status(g.platform_actor, data['kind'], data['id']) if 'id' in data
                  else dict(mode='verified_account_tools', ai_provider_used=False))
        return jsonify({**result, 'message': _TOPICS[topic]})

    @bp.post('/api/assistant/orders/<kind>/<identifier>/cancel')
    @verified_account
    def cancel(kind, identifier):
        data = request.get_json()
        if set(data) != {'consent', 'expected_state', 'version'}:
            raise ValueError('Invalid fields')
        return jsonify(tools().cancel(g.platform_actor, kind, identifier, data['consent'],
                                      data['expected_state'], data['version']))

    @bp.post('/api/assistant/orders/<kind>/<identifier>/support')
    @verified_account
    def support(kind, identifier):
        data = request.get_json()
        if set(data) != {'request_type', 'reason', 'request_key', 'consent'}:
            raise ValueError('Invalid fields')
        return jsonify(tools().request_support(g.platform_actor, kind, identifier, data['request_type'],
                                               data['reason'], data['request_key'], data['consent'])), 201

    app.register_blueprint(bp)
    @app.context_processor
    def available():
        return {'order_assistant_available': True}
