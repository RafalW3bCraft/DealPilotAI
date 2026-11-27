"""Sandbox-only staging entrypoint. No private-network publication is automatic."""
import os
from config import Config
from web_dashboard_clean import create_app

if os.environ.get('DEMO_MODE', 'false').lower() in ('1', 'true', 'yes'):
    raise RuntimeError('Staging forbids DEMO_MODE because it can open legacy dashboard routes')
if os.environ.get('PAYPAL_ENV','sandbox') != 'sandbox':
    raise RuntimeError('Staging requires PayPal sandbox')
for flag in ('ENABLE_TELEGRAPH','ENABLE_CMC'):
    if os.environ.get(flag,'false').lower()=='true':
        raise RuntimeError('Sponsor integration is not accepted for staging')
if not os.environ.get('COMMERCE_DATABASE_URL','').startswith(('postgresql://','postgresql+')):
    raise RuntimeError('Staging requires PostgreSQL')
app=create_app(Config())
# Firebase Hosting forwards only this cookie to Cloud Run. Enabled accounts
# use the same opaque database session; public activation has separate gates.
app.config['SESSION_COOKIE_NAME'] = '__session'
