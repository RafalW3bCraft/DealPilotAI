from types import SimpleNamespace
from flask import Flask
from web.market_references import register_market


def test_disabled_panel_never_fetches_and_labels_reference():
    app=Flask(__name__,template_folder='../../templates')
    # Use the repository's templates explicitly, independent of test cwd.
    from pathlib import Path
    app.template_folder=str(Path(__file__).resolve().parents[2]/'templates')
    app.secret_key='test-only'
    config=SimpleNamespace(ENABLE_CMC=False,DEMO_MODE=True,DASHBOARD_TOKEN='')
    app.extensions['dealpilot']={'config':config}
    app.add_url_rule('/merchant',endpoint='commerce.merchant',view_func=lambda:'merchant')
    app.add_url_rule('/shop',endpoint='commerce.shop',view_func=lambda:'shop')
    # A lightweight loader isolates the panel from unrelated shared navigation.
    from jinja2 import ChoiceLoader,DictLoader
    app.jinja_loader=ChoiceLoader([DictLoader({'commerce_base.html':'{% block content %}{% endblock %}'}),app.jinja_loader])
    register_market(app,config)
    response=app.test_client().get('/merchant/market-references')
    assert response.status_code==200
    assert b'disabled' in response.data and b'catalog currency' in response.data
    assert 'cmc_market' not in app.extensions
