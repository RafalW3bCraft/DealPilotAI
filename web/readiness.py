"""Side-effect-free dependency selection for the running commerce profile.

Storage readiness checks connectivity. Installed adapters establish configuration,
not provider availability or payment settlement; this probe never calls them.
"""


def commerce_readiness(config, storage, *, qday=None, paypal=None):
    """Return readiness and non-sensitive checks without constructing services."""
    checkout = bool(getattr(config, 'ENABLE_MERCHANT_CHECKOUT', False))
    platform = bool(getattr(config, 'ENABLE_PLATFORM', False))
    requires_storage = checkout or platform or any(
        bool(getattr(config, flag, False))
        for flag in ('ENABLE_SHOPPER_ACCOUNTS', 'ENABLE_MERCHANT_ACCOUNTS')
    )
    checks = {
        'paypal_credentials_present': bool(getattr(config, 'paypal_configured', False)),
    }
    ready = True
    if requires_storage:
        try:
            checks['commerce_storage'] = storage is not None and bool(storage.ready())
        except Exception:
            checks['commerce_storage'] = False
        ready = checks['commerce_storage']

    if checkout:
        if not platform:
            checks['payment_rail_configured'] = checks['paypal_credentials_present']
            ready = ready and checks['payment_rail_configured']
        else:
            rails = []
            if getattr(config, 'ENABLE_QDAY_TESTNET_CHECKOUT', False):
                checks['qday_checkout'] = qday is not None
                rails.append(checks['qday_checkout'])
            if getattr(config, 'ENABLE_TENANT_PAYPAL_SANDBOX', False):
                checks['tenant_paypal_checkout'] = (
                    checks['paypal_credentials_present']
                    and paypal is not None
                    and getattr(paypal, 'gateway', None) is not None
                )
                rails.append(checks['tenant_paypal_checkout'])
            checks['payment_rail_configured'] = bool(rails) and all(rails)
            ready = ready and checks['payment_rail_configured']
    return ready, checks
