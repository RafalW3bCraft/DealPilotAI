"""Browser protections for the account and platform surfaces."""


def register_response_protection(app):
    """Apply baseline protection even to gated routes and Flask error responses.

    A disabled-account 404 must not become a cached response after activation.
    Existing route CSPs remain intact; legacy pages need their own CSP migration.
    """
    from flask import request
    private = ('/shopper', '/workspace', '/owner', '/reservations', '/goods-orders',
               '/service-requests', '/messenger', '/community', '/merchant', '/checkout', '/receipt', '/orders')

    @app.after_request
    def protected_response(response):
        response.headers.setdefault('X-Content-Type-Options', 'nosniff')
        response.headers.setdefault('X-Frame-Options', 'DENY')
        response.headers.setdefault('Referrer-Policy', 'no-referrer')
        response.headers.setdefault('Permissions-Policy', 'camera=(), microphone=(), geolocation=()')
        if (response.status_code >= 400 or request.path.startswith('/api/')
                or any(request.path == prefix or request.path.startswith(prefix + '/') for prefix in private)):
            response.headers['Cache-Control'] = 'no-store'
        return response


def platform_headers(response):
    response.headers['Content-Security-Policy'] = (
        "default-src 'self'; base-uri 'self'; object-src 'none'; frame-ancestors 'none'; "
        "form-action 'self'; script-src 'self' https://www.gstatic.com; style-src 'self'; "
        "img-src 'self' data: https:; connect-src 'self' https://identitytoolkit.googleapis.com "
        "https://securetoken.googleapis.com; frame-src 'none'"
    )
    response.headers['X-Content-Type-Options'] = 'nosniff'
    response.headers['X-Frame-Options'] = 'DENY'
    response.headers['Referrer-Policy'] = 'no-referrer'
    response.headers['Permissions-Policy'] = 'camera=(), microphone=(), geolocation=()'
    return response
