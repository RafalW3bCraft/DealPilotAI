#!/usr/bin/env python3
"""Loopback-only evaluation with synthetic catalog, real quotes and Flagsmith.

No root dotenv, AI provider charge, PayPal client, wallet or money operation.
State is durable and private; restarting preserves the event ledger and identity
secret. This is not the hosted merchant storefront.
"""
import argparse
import fcntl
import importlib.util
import json
import os
from pathlib import Path
import secrets
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))


def evaluation_secrets(bootstrap):
    """Serialize first publication so concurrent starters reuse one identity key."""
    path = bootstrap.PRIVATE / 'evaluation-secrets.json'
    lock = bootstrap.PRIVATE / 'evaluation-secrets.lock'
    fd = os.open(lock, os.O_CREAT | os.O_RDWR | os.O_NOFOLLOW, 0o600)
    with os.fdopen(fd, 'a+') as file:
        os.fchmod(file.fileno(), 0o600)
        fcntl.flock(file.fileno(), fcntl.LOCK_EX)
        if not path.exists():
            bootstrap.write_private(path, {k: secrets.token_urlsafe(48) for k in ['session','identity','dashboard']})
        return bootstrap.read_private(path)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--port', type=int, default=5058)
    args = parser.parse_args()
    if not 1024 <= args.port <= 65535:
        parser.error('Port must be 1024..65535')
    spec = importlib.util.spec_from_file_location('local_bootstrap', ROOT / 'flagsmith/bootstrap.py')
    b = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(b)
    handoff = b.read_private(b.HANDOFF)
    envs = [e for e in handoff['environments'] if e['name'] == 'Development']
    if len(envs) != 1:
        parser.error('Exactly one local Development environment is required')
    saved = evaluation_secrets(b)
    for name in list(os.environ):
        if name.startswith('ENABLE_'):
            os.environ[name] = 'false'
    os.environ.update({
        'PYTHON_DOTENV_DISABLED':'1', 'DEMO_MODE':'true',
        'FLASK_SECRET_KEY':saved['session'], 'DASHBOARD_TOKEN':saved['dashboard'],
        'FLAGSMITH_EXPERIMENT_ENABLED':'true', 'FLAGSMITH_IDENTITY_SECRET':saved['identity'],
        'FLAGSMITH_ENVIRONMENT_KEY':envs[0]['api_key'],
        'FLAGSMITH_API_URL':'http://127.0.0.1:8000/api/v1/',
        'FLAGSMITH_EVENTS_API_URL':'http://127.0.0.1:8000/api/',
        'ENABLE_MERCHANT_CHECKOUT':'true', 'DATABASE_URL':'',
        'COMMERCE_DATABASE_URL':'sqlite:///'+str(b.PRIVATE/'evaluation.db'),
        'AI_PROVIDER':'', 'OPENAI_API_KEY':'', 'FEATHERLESS_API_KEY':'',
        'PAYPAL_CLIENT_ID':'', 'PAYPAL_CLIENT_SECRET':'', 'PAYPAL_WEBHOOK_ID':'',
        'PREFERRED_URL_SCHEME':'http','APP_BASE_URL':f'http://127.0.0.1:{args.port}',
    })
    from commerce.storage import CommerceStorage
    from integrations.flagsmith.workflow import initialize_schema
    from config import Config
    from web_dashboard_clean import create_app
    storage = CommerceStorage(os.environ['COMMERCE_DATABASE_URL'])
    initialize_schema(storage.engine)
    storage.engine.dispose()
    config = Config()
    app = create_app(config)
    with app.test_request_context('/'):
        from web.commerce_routes import _build_services
        services = _build_services(config)
    workflow = services.get('experiment_workflow')
    if workflow is None or workflow.sdk.diagnostics.get('configuration') != 'ready':
        raise RuntimeError('Flagsmith evaluation client is not ready; refusing synthetic event evidence')
    print(json.dumps({'url':f'http://127.0.0.1:{args.port}/shop','catalog':'synthetic evaluation fixtures',
        'recommendations':'deterministic catalog ranking, not model inference','payments_enabled':False}),flush=True)
    try:
        app.run(host='127.0.0.1',port=args.port,debug=False,use_reloader=False)
    finally:
        workflow.sdk.close()
        app.data_manager.stop()
        services['storage'].engine.dispose()


if __name__ == '__main__':
    main()
