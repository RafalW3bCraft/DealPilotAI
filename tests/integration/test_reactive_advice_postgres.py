"""Real disposable PostgreSQL; synthetic chains and model, no sponsor settlement."""
from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
from threading import Event
import json
from types import SimpleNamespace

import pytest
from sqlalchemy import delete, select, update

pytest.importorskip('eth_hash.auto', reason='Install requirements-reactive.txt')

from commerce.merchant_directory import platform_memberships
from commerce.reactive_advice import AdviceGrant, ReactiveAdvice, migrate_advice, runs, usage
from tests.commerce.test_reactive_verified_loop import inputs, SKU
from tests.integration.test_tenant_reservations_postgres import postgres_inventory  # noqa: F401

ANSWER = ('{"intent_summary":"Compare merchant options","items":[{"sku":"SKU-1",'
    '"reason":"Catalog match","price":"0.01","currency":"USD"}],"tradeoffs":"",'
    '"missing_info":[],"cart_proposal":[{"sku":"SKU-1","quantity":1}],"confidence":"low"}')


@pytest.fixture
def workflow(postgres_inventory):
    directory, catalog, _ = postgres_inventory
    migrate_advice(directory.engine)
    org = directory.memberships('merchant')[0]['organization_id']
    now = [2_000_000_000]
    grant = AdviceGrant('merchant', org, {SKU: 'SKU-1'}, now[0] + 3600, 2)
    policy, rpcs, refs = inputs()
    calls = []
    def provider(messages):
        calls.append(messages)
        return ANSWER
    service = ReactiveAdvice(directory, policy, grant, config=SimpleNamespace(AI_MAX_RETRIES=0),
        provider=provider, clock=lambda: now[0])
    return service, rpcs, refs, calls, now, catalog


def run(workflow, **kwargs):
    service, rpcs, refs, *_ = workflow
    return service.run(rpcs, refs, inference_authorized=True, **kwargs)


def test_verified_loop_runs_grounded_model_once_and_survives_restart(workflow):
    service, _, _, calls, _, _ = workflow
    first = run(workflow)
    assert first['state'] == 'COMPLETED' and first['fresh_chain_check']
    assert first['result']['recommendation']['items'][0]['price'] == '12.50'
    assert 'cart_proposal' not in first['result']['recommendation']
    assert first['evidence_kind'] == 'synthetic-model'
    assert len(calls) == 1
    restarted = ReactiveAdvice(service.directory, service.policy, service.grant,
        config=service.config, provider=service.provider, clock=service.clock)
    second = restarted.run(workflow[1], workflow[2], inference_authorized=True)
    assert second['replayed'] and second['result'] == first['result']
    assert len(calls) == 1
    historical = restarted.get(first['id'])
    assert historical['fresh_chain_check'] is False
    assert historical['result'] == first['result']
    with service.engine.connect() as conn:
        assert len(conn.execute(select(runs)).all()) == 1


def test_no_inference_without_explicit_authority_or_valid_loop(workflow):
    service, rpcs, refs, calls, *_ = workflow
    with pytest.raises(PermissionError):
        service.run(rpcs, refs)
    assert not any(rpc.calls for rpc in rpcs) and not calls
    rpcs[0].responses['eth_chainId'] = '0x1'
    with pytest.raises(ValueError):
        run(workflow)
    assert not calls
    with service.engine.connect() as conn:
        assert not conn.execute(select(runs)).all()


def test_concurrent_duplicate_never_bills_twice(workflow):
    with ThreadPoolExecutor(max_workers=4) as pool:
        results = list(pool.map(lambda _: run(workflow), range(4)))
    assert len(workflow[3]) == 1
    assert len({result['id'] for result in results}) == 1
    assert all(result['state'] in {'CLAIMED', 'COMPLETED'} for result in results)
    with workflow[0].engine.connect() as conn:
        assert conn.execute(select(usage.c.attempts)).scalar_one() == 1


def test_provider_failure_is_durable_and_never_automatically_retried(workflow):
    service = workflow[0]
    calls = []
    def fail(messages):
        calls.append(messages)
        raise RuntimeError('secret provider detail')
    service.provider = fail
    result = run(workflow)
    assert result['state'] == 'UNAVAILABLE'
    assert result['result'] is None and 'secret' not in str(result)
    assert run(workflow)['replayed'] and len(calls) == 1


def test_uncertain_crash_claim_is_not_restarted(workflow, monkeypatch):
    service, _, _, calls, *_ = workflow
    def crash(*args, **kwargs):
        raise KeyboardInterrupt('simulated process termination after claim')
    monkeypatch.setattr(service, '_infer', crash)
    with pytest.raises(KeyboardInterrupt):
        run(workflow)
    monkeypatch.undo()
    replay = run(workflow)
    assert replay['state'] == 'CLAIMED' and replay['result'] is None and not calls


@pytest.mark.parametrize('role', ['viewer', 'revoked', 'suspended'])
def test_current_merchant_authority_is_required(workflow, role):
    service, _, _, calls, *_ = workflow
    with service.engine.begin() as conn:
        if role == 'revoked':
            conn.execute(delete(platform_memberships).where(platform_memberships.c.actor_id == 'merchant'))
        elif role == 'viewer':
            conn.execute(update(platform_memberships).values(role='viewer'))
        else:
            from commerce.merchant_directory import storefronts
            conn.execute(update(storefronts).values(status='suspended'))
    with pytest.raises(PermissionError):
        run(workflow)
    assert not calls


def test_revocation_during_model_response_hides_result_and_marks_review(workflow):
    service, _, _, calls, *_ = workflow
    actual = service.provider
    def revoke(messages):
        response = actual(messages)
        with service.engine.begin() as conn:
            conn.execute(delete(platform_memberships).where(platform_memberships.c.actor_id == 'merchant'))
        return response
    service.provider = revoke
    with pytest.raises(PermissionError):
        run(workflow)
    assert len(calls) == 1
    with service.engine.connect() as conn:
        row = conn.execute(select(runs)).mappings().one()
    assert row['state'] == 'REVIEW' and row['result_json'] is None


def test_expired_grant_and_missing_catalog_do_not_call_model(workflow):
    service, _, _, calls, now, catalog = workflow
    now[0] = service.grant.expires_at
    with pytest.raises(PermissionError):
        run(workflow)
    now[0] -= 1
    from tests.commerce.test_merchant_catalog import product
    catalog.upsert('merchant', [product(active=False, stock=1)])
    result = run(workflow)
    assert result['state'] == 'UNAVAILABLE' and not calls


def test_quota_counts_uncertain_calls_and_cannot_be_reset_by_reopening(workflow, monkeypatch):
    service, _, _, _, _, _ = workflow
    service.grant = replace(service.grant, max_daily_calls=1)
    assert run(workflow)['state'] == 'COMPLETED'
    # A second synthetic logical origin, not merely another delivery.
    verified = service._verify(workflow[1], workflow[2])
    other = replace(verified, origin=replace(verified.origin, tx_hash='0x' + 'ab' * 32),
        callback=replace(verified.callback, event_id='0x' + 'ac' * 32))
    monkeypatch.setattr(service, '_verify', lambda *args: other)
    with pytest.raises(PermissionError, match='quota'):
        run(workflow)
    with service.engine.connect() as conn:
        assert conn.execute(select(usage.c.attempts)).scalar_one() == 1
        assert len(conn.execute(select(runs)).all()) == 1


def test_other_actor_or_reorg_cannot_reuse_a_prior_claim(workflow, monkeypatch):
    service, rpcs, refs, calls, *_ = workflow
    first = run(workflow)
    with service.engine.begin() as conn:
        conn.execute(platform_memberships.insert().values(actor_id='other',
            organization_id=service.grant.organization_id, role='operator'))
    other = ReactiveAdvice(service.directory, service.policy, replace(service.grant, actor='other'),
        config=service.config, provider=service.provider, clock=service.clock)
    with pytest.raises(PermissionError):
        other.get(first['id'])
    with pytest.raises(ValueError, match='conflict'):
        other.run(rpcs, refs, inference_authorized=True)
    verified = service._verify(rpcs, refs)
    monkeypatch.setattr(service, '_verify', lambda *args: replace(verified,
        origin_block_hash='0x' + 'ac' * 32, callback=replace(verified.callback, event_id='0x' + 'ac' * 32)))
    with pytest.raises(ValueError, match='conflict'):
        run(workflow)
    assert len(calls) == 1


def test_expiry_during_rpc_and_provider_response_fails_closed(workflow):
    service, rpcs, _, calls, now, _ = workflow
    original = rpcs[2].call
    def expire(method, params):
        now[0] = service.grant.expires_at
        return original(method, params)
    rpcs[2].call = expire
    with pytest.raises(PermissionError):
        run(workflow)
    assert not calls


def test_live_provider_must_not_automatically_retry(workflow):
    service = workflow[0]
    with pytest.raises(ValueError, match='retry'):
        ReactiveAdvice(service.directory, service.policy, service.grant,
            config=SimpleNamespace(AI_MAX_RETRIES=1), provider=None, clock=service.clock)


def test_schema_is_explicit_repeatable_and_claim_transaction_rolls_back(workflow, monkeypatch):
    service = workflow[0]
    migrate_advice(service.engine)
    original = service._claim
    def fail_after_claim(*args):
        row = original(*args)
        assert row[1] is True
        raise RuntimeError('simulated application failure after durable claim')
    monkeypatch.setattr(service, '_claim', fail_after_claim)
    with pytest.raises(RuntimeError):
        run(workflow)
    monkeypatch.undo()
    assert run(workflow)['state'] == 'CLAIMED'


def test_revocation_while_a_duplicate_is_pending_blocks_later_read(workflow):
    service = workflow[0]
    entered, release = Event(), Event()
    provider = service.provider
    def delayed(messages):
        entered.set()
        assert release.wait(10)
        return provider(messages)
    service.provider = delayed
    with ThreadPoolExecutor(max_workers=1) as pool:
        future = pool.submit(run, workflow)
        assert entered.wait(10)
        try:
            assert run(workflow)['state'] == 'CLAIMED'
            with service.engine.begin() as conn:
                conn.execute(delete(platform_memberships).where(platform_memberships.c.actor_id == 'merchant'))
        finally:
            release.set()
        with pytest.raises(PermissionError):
            future.result(timeout=10)


@pytest.mark.parametrize('column', ['evidence_json', 'grant_json', 'binding_sha256', 'result_json', 'model_transport'])
def test_retained_evidence_and_output_single_field_tampering_fails_closed(workflow, column):
    service = workflow[0]
    first = run(workflow)
    with service.engine.begin() as conn:
        # Privileged corruption fixture simulates a damaged restore, bypassing the
        # separately tested write guard only inside this disposable private schema.
        conn.exec_driver_sql('ALTER TABLE reactive_advice_runs DISABLE TRIGGER reactive_advice_runs_immutable')
        row = conn.execute(select(runs)).mappings().one()
        value = row[column]
        if column == 'evidence_json':
            value = json.loads(value)
            value['origin_block_hash'] = '0x' + '99' * 32
            value = json.dumps(value)
        elif column == 'grant_json':
            value = json.loads(value)
            value['actor'] = 'someone-else'
            value = json.dumps(value)
        elif column == 'result_json':
            value = json.loads(value)
            value['recommendation']['intent_summary'] = 'Changed advice'
            value = json.dumps(value)
        elif column == 'model_transport':
            value = 'provider-api'
        else:
            value = '00' * 32
        conn.execute(update(runs).values(**{column: value}))
        conn.exec_driver_sql('ALTER TABLE reactive_advice_runs ENABLE TRIGGER reactive_advice_runs_immutable')
    with pytest.raises(ValueError):
        service.get(first['id'])


@pytest.mark.parametrize('constraint', ['reactive_advice_state', 'reactive_advice_result',
    'reactive_advice_runs_origin_key_key', 'reactive_advice_runs_organization_id_fkey'])
def test_schema_guard_rejects_same_named_weakened_constraints(workflow, constraint):
    service = workflow[0]
    with service.engine.begin() as conn:
        # Constant names from this test's parameter list, never untrusted configuration.
        conn.exec_driver_sql(f'ALTER TABLE reactive_advice_runs DROP CONSTRAINT {constraint}')
        conn.exec_driver_sql(f'ALTER TABLE reactive_advice_runs ADD CONSTRAINT {constraint} CHECK(TRUE)')
    with pytest.raises(RuntimeError, match='constraints differ'):
        ReactiveAdvice(service.directory, service.policy, service.grant, config=service.config)


def test_injected_model_is_labeled_synthetic_despite_configured_provider_name(workflow):
    old = workflow[0]
    worker = ReactiveAdvice(old.directory, old.policy, old.grant,
        config=SimpleNamespace(AI_MAX_RETRIES=0, AI_PROVIDER='featherless'), provider=old.provider, clock=old.clock)
    result = worker.run(workflow[1], workflow[2], inference_authorized=True)
    assert result['result']['provider'] == 'featherless'
    assert result['evidence_kind'] == 'synthetic-model' and result['model_transport'] == 'injected'


def test_provider_settings_are_frozen_after_validation_and_secrets_excluded_from_repr(workflow):
    old = workflow[0]
    config = SimpleNamespace(AI_MAX_RETRIES=0, AI_TIMEOUT_SECONDS=10, OPENAI_API_KEY='sensitive-marker')
    worker = ReactiveAdvice(old.directory, old.policy, old.grant, config=config, provider=old.provider, clock=old.clock)
    config.AI_MAX_RETRIES, config.AI_TIMEOUT_SECONDS = 2, 60
    assert worker.config.AI_MAX_RETRIES == 0 and worker.config.AI_TIMEOUT_SECONDS == 10
    assert 'sensitive-marker' not in repr(worker.config)
    assert worker.run(workflow[1], workflow[2], inference_authorized=True)['state'] == 'COMPLETED'


def test_catalog_change_while_model_runs_does_not_publish_stale_advice(workflow):
    service, _, _, calls, _, catalog = workflow
    original = service.provider
    def changing(messages):
        from tests.commerce.test_merchant_catalog import product
        answer = original(messages)
        catalog.upsert('merchant', [product(price='20.00', version=1, stock=1)])
        return answer
    service.provider = changing
    result = run(workflow)
    assert result['state'] == 'UNAVAILABLE' and result['result'] is None and len(calls) == 1
    assert str(catalog.products('merchant')[0].price) == '20.00'


def test_stored_confirmation_count_cannot_be_changed_independently(workflow):
    service = workflow[0]
    result = run(workflow)
    with service.engine.begin() as conn:
        conn.exec_driver_sql('ALTER TABLE reactive_advice_runs DISABLE TRIGGER reactive_advice_runs_immutable')
        row = conn.execute(select(runs)).mappings().one()
        evidence = json.loads(row['evidence_json'])
        evidence['callback']['confirmations'] = 0
        conn.execute(update(runs).values(evidence_json=json.dumps(evidence)))
        conn.exec_driver_sql('ALTER TABLE reactive_advice_runs ENABLE TRIGGER reactive_advice_runs_immutable')
    with pytest.raises(ValueError, match='integrity'):
        service.get(result['id'])


def test_real_provider_code_path_uses_frozen_sdk_limits_with_local_double(workflow, monkeypatch):
    from ai.agent import AIShoppingService
    from ai import providers
    old = workflow[0]
    config = SimpleNamespace(AI_MAX_RETRIES=0, AI_TIMEOUT_SECONDS=10,
        AI_PROVIDER='featherless', FEATHERLESS_API_KEY='sensitive-marker')
    client_parameters, completion_calls = [], []
    def build(**kwargs):
        client_parameters.append(kwargs)
        return object()
    def complete(*args, **kwargs):
        completion_calls.append(kwargs)
        return ANSWER
    monkeypatch.setattr(AIShoppingService, '_build_openai_client', staticmethod(build))
    monkeypatch.setattr(providers, 'complete', complete)
    worker = ReactiveAdvice(old.directory, old.policy, old.grant, config=config, clock=old.clock)
    config.AI_MAX_RETRIES, config.AI_TIMEOUT_SECONDS = 2, 60
    result = worker.run(workflow[1], workflow[2], inference_authorized=True)
    assert result['state'] == 'COMPLETED' and result['model_transport'] == 'provider-api'
    assert client_parameters[0]['max_retries'] == 0 and client_parameters[0]['timeout'] == 10
    assert len(completion_calls) == 1 and 'sensitive-marker' not in str(result)


def test_operator_cli_migrate_run_and_historical_get_with_synthetic_transports(workflow, tmp_path, monkeypatch):
    from dataclasses import asdict
    from scripts import reactive_advice as cli
    from tests.security.test_reactive_runtime import arguments
    old = workflow[0]
    monkeypatch.setattr(cli, '_source', lambda: dict(commit='a' * 40, tracked_changes=False, untracked_runtime_paths=[]))
    monkeypatch.setenv('COMMERCE_DATABASE_URL', old.engine.url.render_as_string(hide_password=False))
    # These replace the public transport and model only for this deterministic test.
    mapping = dict(zip((84532, 5318007, 1301), workflow[1]))
    monkeypatch.setattr('integrations.reactive.runtime.PublicTestnetRPC', mapping.__getitem__)
    original_infer = old._infer
    monkeypatch.setattr(ReactiveAdvice, '_infer', lambda self, verified, slug: original_infer(verified, slug))
    path = tmp_path / 'manifest.json'
    path.write_text(json.dumps(dict(version=1, policy=asdict(old.policy), grant=old.grant.payload)))
    assert cli.main(['migrate', '--output', str(tmp_path / 'migration.json')]) == 0
    output = tmp_path / 'advice.json'
    args = arguments(path, output)
    args[0] = 'run'
    assert cli.main(args + ['--authorize-inference']) == 0
    record = json.loads(output.read_text())
    assert record['result']['state'] == 'COMPLETED'
    identity = record['result']['id']
    historical = tmp_path / 'history.json'
    assert cli.main(['get', '--manifest', str(path), '--id', identity, '--output', str(historical)]) == 0
    assert json.loads(historical.read_text())['result']['fresh_chain_check'] is False


@pytest.mark.parametrize('sql', [
    'DELETE FROM reactive_advice_runs', 'TRUNCATE reactive_advice_runs',
    "UPDATE reactive_advice_runs SET state='CLAIMED',result_json=NULL,result_sha256=NULL",
    'DELETE FROM reactive_advice_usage', 'TRUNCATE reactive_advice_usage',
    'UPDATE reactive_advice_usage SET attempts=0',
    'DELETE FROM reactive_advice_schema', 'TRUNCATE reactive_advice_schema',
    "UPDATE reactive_advice_schema SET checksum='bad'",
])
def test_database_guards_preserve_claim_and_quota_history(workflow, sql):
    from sqlalchemy.exc import DBAPIError
    service = workflow[0]
    result = run(workflow)
    with pytest.raises(DBAPIError):
        with service.engine.begin() as conn:
            conn.exec_driver_sql(sql)
    assert service.get(result['id'])['state'] == 'COMPLETED'


def test_wrong_table_fk_and_disabled_guard_are_rejected(workflow):
    service = workflow[0]
    with service.engine.begin() as conn:
        conn.exec_driver_sql('ALTER TABLE reactive_advice_runs DROP CONSTRAINT reactive_advice_runs_organization_id_fkey')
        conn.exec_driver_sql('ALTER TABLE reactive_advice_usage ADD CONSTRAINT reactive_advice_runs_organization_id_fkey '
            'FOREIGN KEY (organization_id) REFERENCES merchant_identity_organizations(id)')
    with pytest.raises(RuntimeError, match='constraints differ'):
        ReactiveAdvice(service.directory, service.policy, service.grant, config=service.config)


def test_local_backup_restore_preserves_claim_quota_and_replay(workflow, tmp_path):
    import os
    import re
    import subprocess
    from sqlalchemy import text
    service = workflow[0]
    original = run(workflow)
    url = service.engine.url
    with service.engine.connect() as conn:
        schema = conn.execute(text('SELECT current_schema()')).scalar_one()
    # Fixture enforces dealpilot_test and creates this private schema; never a production drop.
    assert url.database == 'dealpilot_test' and re.fullmatch('holds_test_[a-f0-9]{32}', schema)
    container = os.environ.get('REACTIVE_TEST_PG_CONTAINER', '')
    args = ['--host', '127.0.0.1' if container else url.host,
        '--port', '5432' if container else str(url.port), '--username', url.username, '--dbname', url.database]
    env = {**os.environ, 'PGPASSWORD': url.password}
    prefix = ['docker', 'exec', '--env', 'PGPASSWORD', container] if container else []
    result = subprocess.run([*prefix, 'pg_dump', *args, '--schema', schema, '--no-owner', '--no-privileges'],
        env=env, check=True, capture_output=True, timeout=30)
    backup = tmp_path / 'synthetic-reactive-backup.sql'
    with backup.open('xb') as stream:
        backup.chmod(0o600)
        stream.write(result.stdout)
    with service.engine.begin() as conn:
        conn.exec_driver_sql(f'DROP SCHEMA {schema} CASCADE')
    service.engine.dispose()
    prefix = ['docker', 'exec', '--interactive', '--env', 'PGPASSWORD', container] if container else []
    subprocess.run([*prefix, 'psql', *args, '--no-psqlrc', '--set', 'ON_ERROR_STOP=1'],
        input=backup.read_bytes(), env=env, check=True, capture_output=True, timeout=30)
    restored = ReactiveAdvice(service.directory, service.policy, service.grant,
        config=service.config, provider=service.provider, clock=service.clock)
    assert restored.get(original['id'])['result'] == original['result']
    assert restored.run(workflow[1], workflow[2], inference_authorized=True)['replayed'] is True
    with restored.engine.connect() as conn:
        assert conn.execute(select(usage.c.attempts)).scalar_one() == 1
    assert len(workflow[3]) == 1
