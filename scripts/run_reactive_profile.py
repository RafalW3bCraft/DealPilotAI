#!/usr/bin/env python3
"""Explicit isolated Reactive sample initialization or verified-session loopback UI.

No dotenv loading, account creation, real inference, wallet action or payment.
Export COMMERCE_DATABASE_URL, FLASK_SECRET_KEY and the Firebase web settings first.
Use a separately created database named dealpilot_reactive_sample on loopback.
"""
import argparse
import os
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))


def main(argv=None):
    os.environ['PYTHON_DOTENV_DISABLED']='1'
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('command', choices=('initialize','serve'))
    parser.add_argument('--owner-uid', help='Public verified Firebase UID, not an email address')
    parser.add_argument('--port', type=int, default=5061)
    parser.add_argument('--catalog', choices=('cables', 'source-kit'),
        help='Initialize only: select the isolated evaluation catalog; existing profiles cannot be switched')
    parser.add_argument('--wallet-journal', help='Optional explicit private local journal path; never a key')
    parser.add_argument('--wallet-id', help='Optional reviewed plan identifier for the private dashboard link')
    args = parser.parse_args(argv)
    if args.wallet_id and not args.wallet_journal:
        parser.error('--wallet-id requires --wallet-journal')
    if args.command == 'initialize' and (args.wallet_id or args.wallet_journal):
        parser.error('Wallet journal options belong to serve, not sample initialization')
    if args.command == 'serve' and args.catalog:
        parser.error('serve derives its catalog from the retained profile; --catalog belongs to initialize')
    app = None
    try:
        from commerce.reactive_sample import initialize_sample, profile_environment, verify_sample_directory, sample_request_policy
        values = profile_environment(os.environ, port=args.port)
        # Set before Config import: a parent commerce .env must never be loaded.
        os.environ.update(values)
        if args.command == 'initialize':
            if not args.owner_uid:
                parser.error('initialize requires --owner-uid')
            import firebase_admin
            from firebase_admin import auth
            import uuid
            firebase = firebase_admin.initialize_app(options={'projectId': values['FIREBASE_PROJECT_ID']},
                name='reactive-sample-bootstrap-' + uuid.uuid4().hex)
            try:
                initialize_sample(values['COMMERCE_DATABASE_URL'], args.owner_uid,
                    verify_identity=lambda uid:auth.get_user(uid, app=firebase), catalog_kind=args.catalog or 'cables')
            finally:
                firebase_admin.delete_app(firebase)
            print('Isolated labelled sample profile initialized. No transaction or model call occurred.')
            return 0
        from commerce.merchant_directory import MerchantDirectory
        directory = MerchantDirectory(values['COMMERCE_DATABASE_URL'], create_schema=False)
        try:
            profile = verify_sample_directory(directory)
        finally:
            directory.close()
        # Derive the store from the retained marker, never a caller override.
        values = profile_environment(os.environ, port=args.port, catalog_kind=profile['catalog_kind'])
        os.environ.update(values)
        from config import Config
        from web_dashboard_clean import create_app
        from commerce.reactive_operations import ReactiveOperations
        from commerce.reactive_foreground_store import ForegroundStore
        from web.reactive_workspace import register_reactive_workspace
        config = Config()
        config.REACTIVE_SAMPLE_PROFILE = True
        app = create_app(config)
        operations = ReactiveOperations(app.extensions['merchant_directory'], require_restricted_role=False)
        ForegroundStore(operations)
        # Administrative role is only allowed by the tightly scoped local sample
        # profile; this must never be used for hosted foreground execution.
        register_reactive_workspace(app, operations, config)
        app.config['REACTIVE_PRIVATE_PROFILE']=True
        if args.wallet_journal:
            from integrations.reactive.wallet_journal import WalletJournal, _id
            from web.reactive_wallet import register_reactive_wallet
            if args.wallet_id:
                app.config['REACTIVE_WALLET_PLAN_ID']=_id(args.wallet_id)
            register_reactive_wallet(app,WalletJournal(args.wallet_journal))
        from flask import jsonify, request
        @app.after_request
        def sample_private(response):
            response.headers['Cache-Control'] = 'no-store'
            return response
        @app.before_request
        def sample_actions_only():
            denied = sample_request_policy(request.method,request.path,
                wallet_registered='reactive_wallet' in app.blueprints)
            if denied:
                status,message=denied
                return jsonify(error=message),status
        print(f'Isolated sample workspace: http://127.0.0.1:{args.port}/workspace/reactive', flush=True)
        print('Sign in with the verified Firebase account. Sample data is not for sale; public payments and model actions are disabled.', flush=True)
        app.run(host='127.0.0.1', port=args.port, debug=False, use_reloader=False)
        return 0
    except Exception as exc:
        # Exception diagnostics may contain DB URLs, provider keys or user details.
        print(f'Reactive sample profile did not start ({type(exc).__name__}); inspect explicit configuration privately.', file=sys.stderr)
        return 1
    finally:
        if app is not None:
            app.data_manager.stop()
            for name in ('shopper_runtime','browser_session_store','merchant_directory'):
                value=app.extensions.get(name)
                if value is not None:
                    value.close()
            if hasattr(app,'commerce_storage'):
                app.commerce_storage.engine.dispose()
            services=app.extensions.get('dealpilot',{})
            if services.get('storage') is not None and hasattr(services['storage'],'engine'):
                services['storage'].engine.dispose()


if __name__ == '__main__':
    raise SystemExit(main())
