"""Original public resources, separate from merchant catalog and financial authority."""
from hashlib import sha256
from io import BytesIO
from pathlib import Path

from flask import Blueprint, abort, render_template, send_file
from web.security_headers import platform_headers


_BUNDLE_ROOT = Path(__file__).resolve().parents[1] / 'docs/pilot/offerings/bundles'
_MAX_BUNDLE_BYTES = 65536
_KITS = (
    ('purchase-comparison', 'Purchase Comparison Workbook',
     'Organize real seller quotes against your requirements with a buying brief, comparison sheet and editable scoring rubric.',
     'dealpilot-purchase-comparison.zip',
     'a2364df8cf6ce22775e54a9a8c5a6a2849385a265d3e41cc7ed284feeffd7e0d'),
    ('catalog-starter', 'Merchant Catalog Starter Kit',
     'Prepare your own product data with a blank import CSV, product worksheet and publishing checklist.',
     'dealpilot-catalog-starter.zip',
     '00c67deb17171e200dcce3163ed1714e4388b965498d332603c3b17642225d87'),
    ('merchant-operations', 'Merchant Operations Checklist Kit',
     'Track manual delivery and stock observations with editable worksheets and an exception runbook.',
     'dealpilot-merchant-operations.zip',
     'e4ca5c5a1ac523116fc601ac132509a3347e3805afb5b8e1cead2194aa2d04c7'),
    ('support-request-organizer', 'Support Request Organizer',
     'Prepare an order support request with a checklist and editable worksheet. Requests still require merchant review; this resource does not execute returns or refunds.',
     'dealpilot-support-request-organizer.zip',
     'f42df1a33a54fa4cc0d77a04799bf97cf1bea5a845596221096c4e4ae9e74836'),
    ('service-requirements', 'Service Requirements Workbook',
     'Describe a service scope, delivery expectations and acceptance criteria before requesting a merchant quote.',
     'dealpilot-service-requirements.zip',
     '68fd5f49cfc7cd6c8594da3ed9f00f63cade1307fb6460770342c6c8fe4bb026'),
)


def register_toolkits(app):
    bp = Blueprint('toolkits', __name__)
    bp.after_request(platform_headers)

    @bp.get('/tools')
    def index():
        kits = [dict(slug=slug, title=title, description=description, sha256=digest)
                for slug, title, description, _, digest in _KITS]
        return render_template('toolkits.html', kits=kits)

    @bp.get('/tools/<slug>/download')
    def download(slug):
        # URL input selects only an allowlisted record, never a filesystem path.
        kit = next((kit for kit in _KITS if kit[0] == slug), None)
        if kit is None:
            abort(404)
        filename, digest = kit[3:]
        try:
            path = _BUNDLE_ROOT / filename
            if path.is_symlink():
                raise ValueError('Invalid resource')
            with path.open('rb') as stream:
                content = stream.read(_MAX_BUNDLE_BYTES + 1)
            if len(content) > _MAX_BUNDLE_BYTES or sha256(content).hexdigest() != digest:
                raise ValueError('Invalid resource')
        except (OSError, ValueError):
            return 'This download is temporarily unavailable. Please try again later.', 503, {
                'Cache-Control': 'no-store', 'Retry-After': '300',
                'Content-Type': 'text/plain; charset=utf-8',
            }
        response = send_file(BytesIO(content), mimetype='application/zip',
                             download_name=filename, as_attachment=True,
                             conditional=True, etag=digest, max_age=3600)
        response.headers['X-Content-Type-Options'] = 'nosniff'
        return response

    app.register_blueprint(bp)
