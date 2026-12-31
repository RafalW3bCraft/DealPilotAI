"""Public original-resource delivery, separate from merchant stock/payments."""
from hashlib import sha256
from pathlib import Path

import pytest
from flask import Flask

from tests.commerce.test_web_routes import _make_app


@pytest.fixture
def library():
    from web.toolkits import register_toolkits
    root = Path(__file__).resolve().parents[2]
    app = Flask(__name__, template_folder=str(root / 'templates'))
    app.secret_key = 'isolated-toolkit-test'
    register_toolkits(app)
    return app.test_client()


def test_public_library_has_downloads_and_no_purchase_promise(library):
    response = library.get('/tools')
    assert response.status_code == 200
    assert b'Free digital resources' in response.data
    assert b'Purchase Comparison Workbook' in response.data
    assert b'Merchant Catalog Starter Kit' in response.data
    assert b'Merchant Operations Checklist Kit' in response.data
    assert b'Support Request Organizer' in response.data
    assert b'Service Requirements Workbook' in response.data
    assert response.data.count(b'/download') == 5
    assert b'No account or payment required' in response.data
    assert b'MIT' in response.data
    assert b'Add to cart' not in response.data
    assert "script-src 'self'" in response.headers['Content-Security-Policy']
    assert "'unsafe-inline'" not in response.headers['Content-Security-Policy']


@pytest.mark.parametrize('slug,name,digest', [
    ('catalog-starter', 'dealpilot-catalog-starter.zip', '00c67deb17171e200dcce3163ed1714e4388b965498d332603c3b17642225d87'),
    ('purchase-comparison', 'dealpilot-purchase-comparison.zip', 'a2364df8cf6ce22775e54a9a8c5a6a2849385a265d3e41cc7ed284feeffd7e0d'),
    ('merchant-operations', 'dealpilot-merchant-operations.zip', 'e4ca5c5a1ac523116fc601ac132509a3347e3805afb5b8e1cead2194aa2d04c7'),
    ('support-request-organizer', 'dealpilot-support-request-organizer.zip', 'f42df1a33a54fa4cc0d77a04799bf97cf1bea5a845596221096c4e4ae9e74836'),
    ('service-requirements', 'dealpilot-service-requirements.zip', '68fd5f49cfc7cd6c8594da3ed9f00f63cade1307fb6460770342c6c8fe4bb026'),
])
def test_public_download_returns_exact_reviewed_zip(library, slug, name, digest):
    response = library.get(f'/tools/{slug}/download')
    assert response.status_code == 200
    assert sha256(response.data).hexdigest() == digest
    assert response.mimetype == 'application/zip'
    assert response.headers['Content-Disposition'] == f'attachment; filename={name}'
    assert response.headers['X-Content-Type-Options'] == 'nosniff'
    assert library.head(f'/tools/{slug}/download').data == b''
    assert library.get(f'/tools/{slug}/download', headers={'If-None-Match': response.headers['ETag']}).status_code == 304


@pytest.mark.parametrize('path', ['unknown', '..', '%2e%2e', '%2fetc%2fpasswd', 'catalog-starter.zip'])
def test_unknown_or_traversal_name_never_selects_file(library, path):
    assert library.get(f'/tools/{path}/download').status_code == 404


@pytest.mark.parametrize('mode', ['missing', 'corrupt', 'oversize', 'symlink'])
def test_invalid_packaged_asset_fails_closed_without_path_disclosure(library, monkeypatch, tmp_path, mode):
    import web.toolkits as module
    monkeypatch.setattr(module, '_BUNDLE_ROOT', tmp_path)
    file = tmp_path / 'dealpilot-catalog-starter.zip'
    if mode == 'corrupt':
        file.write_bytes(b'not the reviewed artifact')
    elif mode == 'oversize':
        file.write_bytes(b'x' * 65537)
    elif mode == 'symlink':
        target = tmp_path / 'private.txt'
        target.write_text('private-test-value')
        file.symlink_to(target)
    response = library.get('/tools/catalog-starter/download')
    assert response.status_code == 503
    assert b'This download is temporarily unavailable' in response.data
    assert str(tmp_path).encode() not in response.data and b'private-test-value' not in response.data


def test_full_application_registers_library_without_catalog_seed(monkeypatch, tmp_path):
    app = _make_app(monkeypatch, tmp_path, DEMO_MODE='false')
    client = app.test_client()
    assert client.get('/tools').status_code == 200
    assert b'href="/tools"' in client.get('/shop').data
    assert client.get('/tools/catalog-starter/download').status_code == 200
    assert client.get('/api/catalog').json == []
