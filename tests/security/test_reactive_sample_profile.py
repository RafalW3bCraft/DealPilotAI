"""Profile isolation contracts; no external Firebase or provider requests."""
from decimal import Decimal
from types import SimpleNamespace

import pytest

from commerce.reactive_sample import validate_sample_url, sample_products, profile_environment, initialize_sample, sample_request_policy


@pytest.mark.parametrize('url', [
    '', 'sqlite:///sample.db', 'postgresql://user:secret@db.example/dealpilot_reactive_sample',
    'postgresql://user:secret@127.0.0.1/dealpilot_test',
    'postgresql://user:secret@/dealpilot_reactive_sample',
    'postgresql://user:secret@127.0.0.1/dealpilot_reactive_sample?options=-csearch_path=public',
])
def test_sample_profile_never_accepts_nonisolated_database(url):
    with pytest.raises(ValueError) as caught:
        validate_sample_url(url)
    assert 'secret' not in str(caught.value)


def test_sample_profile_accepts_only_explicit_loopback_database():
    url = 'postgresql+psycopg://operator:hidden@127.0.0.1:52749/dealpilot_reactive_sample'
    assert validate_sample_url(url).database == 'dealpilot_reactive_sample'


def test_three_sample_products_are_labelled_and_not_claimed_as_real_offerings():
    items = sample_products()
    assert len(items) == 3 and len({item.sku for item in items}) == 3
    assert all(item.title.startswith('SAMPLE · ') and 'not for sale' in item.description.lower() for item in items)
    assert all(item.currency == 'USD' and item.active for item in items)
    assert len({item.price for item in items}) == 3
    assert all(isinstance(item.price, Decimal) for item in items)


def test_source_kit_is_an_explicit_zero_stock_read_only_evaluation():
    item, = sample_products('source-kit')
    assert item.sku == 'DP-WEB-SOURCE-001'
    assert item.offering_type == 'service' and item.stock == 0 and item.available
    assert item.title.startswith('SAMPLE · ') and 'not for sale' in item.description
    assert 'MIT' in item.rights_evidence and 'no delivery commitment' in item.delivery_terms
    values = profile_environment(configured(), port=5080, catalog_kind='source-kit')
    assert values['PRIMARY_STORE_SLUG'] == 'reactive-sample-source-kit'
    assert values['ENABLE_MERCHANT_CHECKOUT'] == 'false'
    assert sample_request_policy('POST', '/api/services/requests')[0] == 403


@pytest.mark.parametrize('kind', ['', None, [], 'hosted', '../source-kit'])
def test_unknown_catalog_never_contacts_firebase(kind):
    with pytest.raises(ValueError):
        initialize_sample(configured()['COMMERCE_DATABASE_URL'], 'operator-uid',
            verify_identity=lambda _: pytest.fail('Unexpected Firebase request'), catalog_kind=kind)


def test_old_cable_manifest_digest_is_preserved():
    from commerce.reactive_sample import _manifest_digest
    # Captured from the actual efa1f6e implementation, before source-kit changes.
    assert _manifest_digest() == 'a8e6357ac0f7668716179a77ee28b0dfec0450dd14457d0ae76cb22c6091b769'
    assert _manifest_digest() != _manifest_digest('source-kit')


def test_serve_cannot_override_a_retained_catalog(monkeypatch):
    from scripts import run_reactive_profile as cli
    monkeypatch.setattr('commerce.reactive_sample.profile_environment',
        lambda *a, **k: pytest.fail('Must reject option before opening profile'))
    with pytest.raises(SystemExit) as error:
        cli.main(['serve', '--catalog', 'source-kit'])
    assert error.value.code == 2


def configured():
    return {'COMMERCE_DATABASE_URL':'postgresql+psycopg://operator:hidden@127.0.0.1:52749/dealpilot_reactive_sample',
        'FLASK_SECRET_KEY':'private-cookie-secret-32-characters',
        'FIREBASE_PROJECT_ID':'test-project','FIREBASE_API_KEY':'public-key',
        'FIREBASE_AUTH_DOMAIN':'test-project.firebaseapp.com','FIREBASE_APP_ID':'test-app',
        'OPENAI_API_KEY':'must-not-be-used','FEATHERLESS_API_KEY':'must-not-be-used',
        'ENABLE_TELEGRAPH':'true','ENABLE_QDAY_TESTNET_CHECKOUT':'true',
        'FLAGSMITH_EXPERIMENT_ENABLED':'true'}


@pytest.mark.parametrize('port', [5060, 5061])
def test_browser_blocked_sip_ports_cannot_be_advertised_for_operator_signin(port):
    with pytest.raises(ValueError, match='browser'):
        profile_environment(configured(), port=port)


def test_profile_closes_financial_and_external_paths_without_fake_auth():
    values = profile_environment(configured(), port=5080)
    assert values['COMMERCE_DATABASE_URL'] == configured()['COMMERCE_DATABASE_URL']
    assert values['ENABLE_PLATFORM'] == 'true' and values['ENABLE_SHOPPER_ACCOUNTS'] == 'true'
    assert values['ENABLE_MERCHANT_CHECKOUT'] == 'false'
    assert values['PLATFORM_SCHEMA_MANAGED'] == 'true' and values['PYTHON_DOTENV_DISABLED'] == '1'
    assert values['APP_BASE_URL'] == 'http://127.0.0.1:5080'
    for field in ('OPENAI_API_KEY','FEATHERLESS_API_KEY','PAYPAL_CLIENT_ID','PAYPAL_CLIENT_SECRET','TELEGRAM_BOT_TOKEN'):
        assert values[field] == ''
    for field in ('ENABLE_TELEGRAPH','ENABLE_CMC','ENABLE_QDAY_TESTNET_CHECKOUT','ENABLE_TENANT_PAYPAL_SANDBOX','FLAGSMITH_EXPERIMENT_ENABLED'):
        assert values[field] == 'false'
    assert 'FAKE_AUTH' not in values


@pytest.mark.parametrize('field', ['FLASK_SECRET_KEY','FIREBASE_PROJECT_ID','FIREBASE_API_KEY','FIREBASE_AUTH_DOMAIN','FIREBASE_APP_ID'])
def test_profile_requires_explicit_real_session_configuration(field):
    values = configured(); values.pop(field)
    with pytest.raises(ValueError):profile_environment(values, port=5080)


def test_initialization_verifies_uid_before_any_database_mutation(monkeypatch):
    touched = []
    monkeypatch.setattr('commerce.reactive_sample._initialize_verified_sample', lambda *args: touched.append(args))
    def unverified(uid):return SimpleNamespace(uid=uid,email_verified=False,disabled=False)
    with pytest.raises(PermissionError):
        initialize_sample(configured()['COMMERCE_DATABASE_URL'], 'operator-uid', verify_identity=unverified)
    assert not touched
    initialize_sample(configured()['COMMERCE_DATABASE_URL'], 'operator-uid',
        verify_identity=lambda uid:SimpleNamespace(uid=uid,email_verified=True,disabled=False))
    assert len(touched) == 1


@pytest.mark.parametrize('path', ['/api/ai/recommend','/cart/quote','/checkout/create',
    '/api/goods/quotes/one/order','/api/stores/sample/goods/quotes','/api/merchant/applications',
    '/api/community/buying-help/threads','/api/workspace/reactive/organization/infer'])
def test_all_non_account_write_paths_are_disabled(path):
    assert sample_request_policy('POST',path)[0] in {403,503}


def test_only_existing_verified_session_flows_are_allowed_to_write():
    assert sample_request_policy('POST','/api/shopper/session') is None
    assert sample_request_policy('POST','/api/shopper/logout') is None
    assert sample_request_policy('GET','/workspace/reactive') is None
    assert sample_request_policy('GET','/api/ai/recommend')[0] == 503


@pytest.mark.parametrize('action',['begin','submitted','lock'])
def test_wallet_journal_posts_require_the_explicit_protected_blueprint(action):
    path='/api/workspace/reactive/wallet/'+'a'*32+'/'+action
    assert sample_request_policy('POST',path)[0] == 403
    assert sample_request_policy('POST',path,wallet_registered=True) is None
    assert sample_request_policy('POST',path,wallet_registered='true')[0] == 403


@pytest.mark.parametrize('action',['prepare','approve-preflight','confirm-receipt','send','infer'])
def test_no_public_activation_or_execution_route_is_enabled(action):
    path='/api/workspace/reactive/wallet/'+'a'*32+'/'+action
    assert sample_request_policy('POST',path,wallet_registered=True)[0]==403
