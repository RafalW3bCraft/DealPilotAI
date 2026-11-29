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
    cleanup = sub.add_parser('cleanup-expired', help='Preview one bounded access-record batch; --apply writes')
    cleanup.add_argument('--apply', action='store_true', help='Delete only old expired sessions/quotas and record audit')
    cleanup.add_argument('--batch-size', type=int, default=500, help='Maximum rows per table, 1–1000')
    cleanup.add_argument('--grace-seconds', type=int, default=3600, help='Expired retention margin, 3600–604800')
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
        import json
        from sqlalchemy import create_engine
        from sqlalchemy.engine import make_url
        from commerce.access_cleanup import cleanup_expired_access
        engine = None
        try:
            parsed = make_url(url)
            connect_args = {'connect_timeout':5} if parsed.get_backend_name() == 'postgresql' else {'timeout':1}
            engine = create_engine(url, hide_parameters=True, connect_args=connect_args)
            report = cleanup_expired_access(engine, apply=args.apply,
                batch_size=args.batch_size, grace_seconds=args.grace_seconds, require_managed_schema=True)
            print(json.dumps(report, sort_keys=True))
        except Exception:
            raise SystemExit('Access cleanup did not complete; check private policy/database configuration.') from None
        finally:
            if engine is not None:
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
