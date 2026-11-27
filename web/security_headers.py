"""Browser protections for the account and platform surfaces."""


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
