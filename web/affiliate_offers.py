"""Read-only public referral display. It cannot create carts, orders or payments."""
from datetime import UTC, datetime

from flask import Blueprint, jsonify, render_template

from web.security_headers import platform_headers


def register_affiliate_offers(app, store=None):
    bp = Blueprint('affiliate_offers', __name__)

    @bp.after_request
    def protect(response):
        response.headers['Cache-Control'] = 'no-store'
        return platform_headers(response)

    @bp.get('/offers')
    def index():
        try:
            items = store.active() if store is not None else []
        except Exception:
            return render_template('affiliate_offers.html', offers=[], unavailable=True), 503
        display = [dict(item, checked_label=datetime.fromtimestamp(item['checked_at'], UTC).strftime('%Y-%m-%d %H:%M UTC'))
                   for item in items]
        return render_template('affiliate_offers.html', offers=display, unavailable=store is None)

    @bp.get('/api/affiliate-offers')
    def active():
        if store is None:
            return jsonify(available=False, offers=[]), 503
        try:
            return jsonify(available=True, offers=store.active())
        except Exception:
            return jsonify(available=False, offers=[]), 503

    app.register_blueprint(bp)
