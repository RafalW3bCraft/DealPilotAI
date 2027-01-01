"""Read-only merchant market references; never used by checkout conversion."""
import os
import threading
from flask import Blueprint, current_app, render_template, request
from web.auth import require_merchant
from web.merchant_identity import current_identity
from integrations.coinmarketcap.market import MarketService
from integrations.coinmarketcap.client import UrllibTransport
from integrations.coinmarketcap.errors import MissingApiKey, QuoteUnavailable, RateLimited


_SERVICE_LOCK = threading.Lock()


def _market_service(app, lock=_SERVICE_LOCK):
    # A shared service keeps caching, rate-limit backoff, and in-flight
    # deduplication effective even when the first requests arrive together.
    with lock:
        service = app.extensions.get('cmc_market')
        if service is None:
            service = MarketService(os.getenv('CMC_API_KEY', ''), UrllibTransport())
            app.extensions['cmc_market'] = service
        return service


def configured_market_service(app, config):
    if getattr(config, 'ENABLE_CMC', False):
        try:
            return _market_service(app)
        except MissingApiKey:
            pass
    return None


def register_market(app,config):
    bp=Blueprint('market_references',__name__)
    @bp.get('/merchant/market-references')
    def panel():
        identity = current_identity()
        if identity is None:
            return require_merchant(_render_panel)()
        return _render_panel()

    def _render_panel():
        symbol=request.args.get('symbol','BTC')
        context_requested = request.args.get('view') == 'market-share'
        share = None
        quote=None
        error=None
        if not getattr(config,'ENABLE_CMC',False):
            error='Market references are disabled until campaign API access is configured.'
        else:
            try:
                service=_market_service(current_app._get_current_object())
                if context_requested:
                    share = service.bitcoin_market_share()
                else:
                    quote = service.latest_usd_quote(symbol)
            except RateLimited:
                error='CoinMarketCap is temporarily rate limited. Try again later.'
            except (QuoteUnavailable,MissingApiKey):
                error='A current market reference is unavailable.'
        response=current_app.make_response(render_template('market_references.html',quote=quote,share=share,error=error,symbol=symbol, account_identity=current_identity()))
        response.headers['Cache-Control']='no-store'
        return response
    app.register_blueprint(bp)
