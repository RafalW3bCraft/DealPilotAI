"""Read-only, owner-scoped operational counts, never a release/payment gate."""
from time import time

from sqlalchemy import func, select

from commerce.browser_sessions import browser_sessions
from commerce.merchant_catalog import tenant_products
from commerce.merchant_directory import storefronts
from commerce.request_limits import request_windows
from commerce.tenant_reservations import inventory_holds, tenant_orders


def owner_operations(directory, actor, orders, *, clock=time, qday=None):
    if not directory.is_platform_owner(actor):
        raise PermissionError('Platform owner access required')
    qday_review = qday.review_count(actor) if qday is not None else None
    now = int(clock())
    with directory.engine.connect() as conn:
        def count(table, *conditions):
            return conn.execute(select(func.count()).select_from(table).where(*conditions)).scalar_one()

        published = conn.execute(select(func.count()).select_from(tenant_products.join(storefronts,
            tenant_products.c.organization_id == storefronts.c.organization_id)).where(
                storefronts.c.status == 'approved', tenant_products.c.content['active'].as_boolean().is_(True))).scalar_one()
        states = dict(conn.execute(select(tenant_orders.c.state, func.count()).group_by(tenant_orders.c.state)).all())
        return {
            'observed_at': now, 'production_readiness_certified': False,
            'catalog': {'approved_stores': count(storefronts, storefronts.c.status == 'approved'),
                        'pending_stores': count(storefronts, storefronts.c.status == 'pending'),
                        'published_offerings': published},
            'payments': {'states': states, 'requires_review': states.get('REQUIRES_REVIEW', 0),
                         'qday_manual_review': qday_review,
                         'sandbox_dispatch_configured': orders.gateway is not None and bool(orders.recipients),
                         'live_money_supported': False,
                         'expired_unsent_orders': count(tenant_orders, tenant_orders.c.state == 'PREPARED',
                                                       tenant_orders.c.expires_at <= now)},
            'cleanup': {'expired_sessions': count(browser_sessions, browser_sessions.c.expires_at <= now),
                        'expired_quota_windows': count(request_windows, request_windows.c.expires_at <= now),
                        'expired_unpaid_holds': count(inventory_holds, inventory_holds.c.state == 'HELD',
                                                     inventory_holds.c.expires_at <= now)},
        }
