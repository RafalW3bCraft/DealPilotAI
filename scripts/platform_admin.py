"""Explicit schema and verified-UID owner provisioning. Never accepts passwords."""
import argparse
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest='command', required=True)
    sub.add_parser('migrate')
    sub.add_parser('cleanup-expired')
    sub.add_parser('expire-inventory-holds')
    sub.add_parser('expire-prepared-orders')
    owner = sub.add_parser('bootstrap-owner')
    owner.add_argument('--firebase-uid', required=True)
    link = sub.add_parser('link-legacy-member')
    link.add_argument('--firebase-uid', required=True)
    link.add_argument('--legacy-user-id', required=True)
    link.add_argument('--organization-id', required=True)
    link.add_argument('--store-slug', required=True)
    args = parser.parse_args()
    # Environment must be selected explicitly by the operator, never inherited
    # by loading an arbitrary workspace's .env or silently selecting SQLite.
    url = os.environ.get('COMMERCE_DATABASE_URL', '')
    if not url:
        parser.error('Set COMMERCE_DATABASE_URL explicitly for the intended environment')
    if args.command == 'migrate':
        from commerce.storage import CommerceStorage
        from commerce.platform_migrations import migrate_platform
        core = CommerceStorage(url)
        core.engine.dispose()
        migrate_platform(url)
        print('Core and platform migrations applied. No catalog data was seeded.')
        return
    if args.command == 'cleanup-expired':
        import time
        from sqlalchemy import create_engine, delete
        from commerce.platform_migrations import verify_platform_schema
        from commerce.browser_sessions import browser_sessions
        from commerce.request_limits import request_windows
        verify_platform_schema(url)
        engine = create_engine(url, hide_parameters=True)
        try:
            with engine.begin() as connection:
                cutoff = int(time.time())
                connection.execute(delete(browser_sessions).where(browser_sessions.c.expires_at <= cutoff))
                connection.execute(delete(request_windows).where(request_windows.c.expires_at <= cutoff))
            print('Expired browser-session and request-quota records removed.')
        finally:
            engine.dispose()
        return
    if args.command in {'expire-inventory-holds', 'expire-prepared-orders'}:
        from commerce.merchant_directory import MerchantDirectory
        from commerce.platform_migrations import verify_platform_schema
        from commerce.tenant_reservations import TenantReservations
        verify_platform_schema(url)
        directory = MerchantDirectory(url, create_schema=False)
        try:
            reservations = TenantReservations(directory)
            if args.command == 'expire-prepared-orders':
                from commerce.tenant_orders import TenantOrders
                count = TenantOrders(reservations).expire_prepared()
                print(f'Expired {count} unsent prepared orders (maximum batch 1000).')
            else:
                count = reservations.expire()
                print(f'Expired {count} unpaid inventory holds (maximum batch 1000).')
        finally:
            directory.close()
        return
    from firebase_admin import auth
    from commerce.firebase_shopper_bootstrap import FirebaseShopperRuntime
    from commerce.merchant_directory import MerchantDirectory
    project = os.environ.get('FIREBASE_PROJECT_ID', '')
    runtime = FirebaseShopperRuntime(project, url, create_schema=False)
    directory = MerchantDirectory(url, create_schema=False)
    try:
        user = auth.get_user(args.firebase_uid, app=runtime.app)
        if user.disabled or not user.email_verified:
            raise RuntimeError('Platform owner must be enabled and email verified')
        actor = runtime.store.resolve_verified_subject('firebase', project, user.uid)
        if args.command == 'bootstrap-owner':
            directory.bootstrap_platform_owner(actor)
            print('Platform owner configured for the verified Firebase UID.')
        else:
            directory.link_legacy_member(actor, args.legacy_user_id, args.organization_id, args.store_slug)
            print('Explicit legacy membership linked. The old account remains intact; store approval is separate.')
    finally:
        directory.close()
        runtime.close()


if __name__ == '__main__':
    main()
