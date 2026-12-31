"""Real disposable PG schema; injected identity, no real accounts or model calls.

Only this fixture relaxes the profile URL gate to the exact generated test schema.
Production loopback/database/URL restrictions are tested separately unchanged.
"""
import os
from types import SimpleNamespace
from uuid import uuid4

import pytest
from sqlalchemy import create_engine, text
from sqlalchemy.engine import make_url

from commerce import reactive_sample as sample
from commerce.merchant_directory import MerchantDirectory


@pytest.fixture(params=['cables', 'source-kit'])
def profile(request, monkeypatch):
    raw = os.environ.get('TEST_POSTGRES_URL')
    if not raw:
        pytest.skip('TEST_POSTGRES_URL required')
    url = make_url(raw)
    assert url.get_backend_name() == 'postgresql' and url.database == 'dealpilot_test'
    schema = 'holds_test_' + uuid4().hex
    admin = create_engine(url, hide_parameters=True)
    with admin.begin() as conn:
        conn.exec_driver_sql(f'CREATE SCHEMA {schema}')
    isolated = url.update_query_dict({'options': '-csearch_path=' + schema}).render_as_string(hide_password=False)
    def exact_test_scope(value):
        assert make_url(value) == make_url(isolated)
        return make_url(value)
    monkeypatch.setattr(sample, 'validate_sample_url', exact_test_scope)
    identity = lambda uid: SimpleNamespace(uid=uid, email_verified=True, disabled=False)
    directory = None
    try:
        record = sample.initialize_sample(isolated, 'test-operator', verify_identity=identity, catalog_kind=request.param)
        directory = MerchantDirectory(isolated, create_schema=False)
        yield request.param, isolated, identity, record, directory
    finally:
        if directory:
            directory.close()
        with admin.begin() as conn:
            conn.exec_driver_sql(f'DROP SCHEMA {schema} CASCADE')
        admin.dispose()


def test_initialize_and_restart_derive_same_catalog_without_rewriting(profile):
    kind, url, identity, record, directory = profile
    assert record == sample.verify_sample_directory(directory)
    assert record['catalog_kind'] == kind
    products = directory.published_products(record['store_slug'])
    assert [item.model_dump() for item in products] == [item.model_dump() for item in sample.sample_products(kind)]
    assert sample.initialize_sample(url, 'test-operator', verify_identity=identity, catalog_kind=kind) == record
    assert directory.published_products(record['store_slug']) == products


def test_existing_catalog_or_owner_cannot_be_replaced(profile):
    kind, url, identity, record, directory = profile
    other = 'source-kit' if kind == 'cables' else 'cables'
    with pytest.raises(PermissionError, match='cannot be switched'):
        sample.initialize_sample(url, 'test-operator', verify_identity=identity, catalog_kind=other)
    with pytest.raises(PermissionError, match='another verified UID'):
        sample.initialize_sample(url, 'other-operator', verify_identity=identity, catalog_kind=kind)
    assert sample.verify_sample_directory(directory) == record


def test_marker_manifest_cannot_select_different_catalog(profile):
    kind, _, _, _, directory = profile
    other = 'source-kit' if kind == 'cables' else 'cables'
    with directory.engine.begin() as conn:
        conn.execute(text('UPDATE reactive_sample_profile SET manifest_sha256=:digest'),
            {'digest': sample._manifest_digest(other)})
    with pytest.raises(RuntimeError, match='identity mismatch'):
        sample.verify_sample_directory(directory)
