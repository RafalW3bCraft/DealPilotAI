"""Read-only merchant market references; never used by checkout conversion."""
import os
import threading
from flask import Blueprint, current_app, jsonify, render_template, request
from web.auth import require_merchant
from integrations.coinmarketcap.market import MarketService
from integrations.coinmarketcap.client import UrllibTransport
from integrations.coinmarketcap.errors import MissingApiKey, QuoteUnavailable, RateLimited


def _market_service(app, lock):
    # A shared service keeps caching, rate-limit backoff, and in-flight
    # deduplication effective even when the first requests arrive together.
    with lock:
        service = app.extensions.get('cmc_market')
        if service is None:
            service = MarketService(os.getenv('CMC_API_KEY', ''), UrllibTransport())
            app.extensions['cmc_market'] = service
        return service


def register_market(app,config):
    service_lock = threading.Lock()
    bp=Blueprint('market_references',__name__)
    @bp.get('/merchant/market-references')
    @require_merchant
    def panel():
        symbol=request.args.get('symbol','BTC')
        quote=None
        error=None
        if not getattr(config,'ENABLE_CMC',False):
            error='Market references are disabled until campaign API access is configured.'
        else:
            try:
                service=_market_service(current_app._get_current_object(),service_lock)
                quote=service.latest_usd_quote(symbol)
            except RateLimited:
                error='CoinMarketCap is temporarily rate limited. Try again later.'
            except (QuoteUnavailable,MissingApiKey):
                error='A current market reference is unavailable.'
        response=current_app.make_response(render_template('market_references.html',quote=quote,error=error,symbol=symbol))
        response.headers['Cache-Control']='no-store'
        return response
    app.register_blueprint(bp)
