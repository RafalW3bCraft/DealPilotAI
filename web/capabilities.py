"""Public feature availability, without credentials or settlement claims."""
from flask import Blueprint, current_app, render_template

from web.security_headers import platform_headers
from integrations.aevum.config import AEVUM_CHAIN_ID, TUSD8, TUSD8_DECIMALS


def register_capabilities(app):
    bp = Blueprint('capabilities', __name__)

    @bp.get('/integrations')
    def index():
        return render_template('integrations.html',
            accounts_available='shopper_sessions' in current_app.extensions,
            stores_available='merchant_directory' in current_app.extensions,
            reactive_workspace_available='reactive_workspace' in current_app.blueprints,
            qday={'chain_id': AEVUM_CHAIN_ID, 'token': TUSD8, 'decimals': TUSD8_DECIMALS})

    @bp.get('/privacy')
    def privacy():
        return render_template('privacy.html')

    @bp.after_request
    def protect(response):
        response.headers['Cache-Control'] = 'no-store'
        return platform_headers(response)

    app.register_blueprint(bp)
