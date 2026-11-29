#!/usr/bin/env python3
"""Run an isolated, loopback-only shopper-account test using Firebase web config."""
import argparse
import json
import os
import secrets
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--firebase-config', required=True, help='Firebase CLI SDK config JSON file')
    parser.add_argument('--port', type=int, default=5055)
    args = parser.parse_args()
    if not 1024 <= args.port <= 65535:
        parser.error('port must be between 1024 and 65535')
    config = json.loads(Path(args.firebase_config).read_text())
    config = config.get('result', {}).get('sdkConfig', config)
    fields = ('projectId', 'apiKey', 'authDomain', 'appId')
    if any(not isinstance(config.get(k), str) or not config[k] for k in fields):
        parser.error('Firebase config must contain projectId, apiKey, authDomain and appId')
    if config['projectId'] != 'dealpilotai-hackathon-261126':
        parser.error('Firebase config must identify the expected DealPilotAI project')
    with tempfile.TemporaryDirectory(prefix='dealpilot-shopper-demo-') as directory:
        values = {
            'PYTHON_DOTENV_DISABLED': '1', 'DEMO_MODE': 'true',
            'FLASK_SECRET_KEY': secrets.token_urlsafe(32),
            'ENABLE_SHOPPER_ACCOUNTS': 'true', 'ENABLE_MERCHANT_ACCOUNTS': 'false',
            'ENABLE_MERCHANT_CHECKOUT': 'true', 'ENABLE_EXTERNAL_AFFILIATE': 'false',
            'ENABLE_CMC': 'false', 'ENABLE_TELEGRAPH': 'false',
            'COMMERCE_DATABASE_URL': 'sqlite:///' + str(Path(directory) / 'demo.db'),
            'DATABASE_URL': '', 'PAYPAL_CLIENT_ID': '', 'PAYPAL_CLIENT_SECRET': '',
            'PAYPAL_WEBHOOK_ID': '', 'OPENAI_API_KEY': '', 'FEATHERLESS_API_KEY': '',
            'AI_PROVIDER': '', 'DASHBOARD_TOKEN': '', 'PREFERRED_URL_SCHEME': 'http',
            'APP_BASE_URL': f'http://127.0.0.1:{args.port}',
            'FIREBASE_PROJECT_ID': config['projectId'], 'FIREBASE_API_KEY': config['apiKey'],
            'FIREBASE_AUTH_DOMAIN': config['authDomain'], 'FIREBASE_APP_ID': config['appId'],
        }
        os.environ.update(values)
        from config import Config
        from web_dashboard_clean import create_app
        app = create_app(Config())
        print(f'Local shopper test: http://127.0.0.1:{args.port}/shopper/account', flush=True)
        print('Local database is temporary; the Firebase account itself is real.', flush=True)
        try:
            app.run(host='127.0.0.1', port=args.port, debug=False, use_reloader=False)
        finally:
            app.data_manager.stop()
            app.extensions['shopper_runtime'].close()
            app.commerce_storage.engine.dispose()


if __name__ == '__main__':
    main()
