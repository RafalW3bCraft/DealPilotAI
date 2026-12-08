"""Bounded provider assertions and owned read-only recovery; no live calls."""
from decimal import Decimal
import json
from unittest.mock import Mock

import pytest

from integrations.telegraph.anjoman_jobs import AnjomanJobClient, JobLookupError
from integrations.telegraph.credentials import credential_id
from integrations.telegraph.errors import AuthorizationDenied, PaymentRejected
from integrations.telegraph.escrow_ledger import EscrowLedger

JOB = '2f9a0000-0000-4000-8000-000000000001'
OTHER_JOB = '2f9a0000-0000-4000-8000-000000000002'


def response(body):
    reply = Mock(status_code=200)
    reply.iter_content.return_value = iter([body])
    return reply


def encoded(**changes):
    body = dict(jobId=JOB, status='complete', costUsd='0.01',
                answer='Compare delivery terms before buying.',
                sources=[{'providerSpecific': {'value': 'unverified reference'}}])
    body.update(changes)
    return json.dumps(body, ensure_ascii=False).encode()


def test_useful_answer_and_opaque_sources_preserved_without_logging_or_payment():
    raw = encoded(answer='Private buying question; <script>untrusted</script>')
    reply = response(raw)
    report = AnjomanJobClient('secret', request=Mock(return_value=reply)).get_job(JOB)
    assert report.answer == 'Private buying question; <script>untrusted</script>'
    assert report.raw_response == raw
    assert report.source_count == 1
    assert report.cost_usd == Decimal('0.01')
    assert 'Private buying' not in repr(report)
    assert 'providerSpecific' not in repr(report)
    assert not hasattr(report, 'settled')
    reply.close.assert_called_once()


def test_unknown_source_shape_remains_opaque_not_assumed_to_be_a_url():
    report = AnjomanJobClient('secret', request=Mock(return_value=response(
        encoded(sources=['javascript:never-fetch', {'newProviderField': [1, True, None]}])))).get_job(JOB)
    assert report.source_count == 2
    assert json.loads(report.raw_response)['sources'][0] == 'javascript:never-fetch'


def test_status_only_jobs_remain_supported_without_invented_output():
    raw = b'{"status":"running","costUsd":null}'
    report = AnjomanJobClient('secret', request=Mock(return_value=response(raw))).get_job(JOB)
    assert report.answer is None and report.source_count == 0
    assert report.raw_response == raw


@pytest.mark.parametrize('changes', [
    {'answer': ['not text']}, {'answer': 'x' * 16385}, {'answer': '\U0001f600' * 4097},
    {'answer': '\ud800'}, {'sources': {}}, {'sources': [None] * 33},
    {'jobId': OTHER_JOB}, {'jobId': None}, {'costUsd': '1e100000'},
    {'costUsd': '1e-100000'}, {'costUsd': 'NaN'}, {'costUsd': True},
    {'costUsd': '0.' + '1' * 200},
])
def test_invalid_result_fails_closed_and_closes_response(changes):
    # ASCII encoding allows the deliberate unpaired JSON surrogate through HTTP.
    body = dict(status='complete', costUsd='0.01')
    body.update(changes)
    raw = json.dumps(body).encode()
    reply = response(raw)
    with pytest.raises(JobLookupError, match='invalid'):
        AnjomanJobClient('secret', request=Mock(return_value=reply)).get_job(JOB)
    reply.close.assert_called_once()


@pytest.mark.parametrize('raw', [
    b'{"status":"complete","costUsd":0,"unknown":NaN}',
    b'{"status":"complete","costUsd":0,"unknown":1e10000000000000000000}',
    b'{"status":"complete","costUsd":0,"x":' + b'[' * 70 + b'0' + b']' * 70 + b'}',
    b'{"status":"complete","costUsd":0,"x":1,"x":2}',
    b'{"status":"complete","costUsd":0,"answer":"\xff"}',
])
def test_unambiguous_bounded_json_required_for_all_fields(raw):
    with pytest.raises(JobLookupError):
        AnjomanJobClient('secret', request=Mock(return_value=response(raw))).get_job(JOB)


@pytest.mark.parametrize('key', ['bad key', 'bad\tkey', 'bad\nkey', 'caf\u00e9', None])
def test_job_client_reuses_strict_credential_policy(key):
    request = Mock()
    with pytest.raises(JobLookupError):
        AnjomanJobClient(key, request=request)
    request.assert_not_called()


@pytest.fixture
def held_job(tmp_path):
    ledger = EscrowLedger(tmp_path / 'held.sqlite', clock=lambda: 1000)
    grant = ledger.authorize(actor='buyer', merchant='shop', workflow='advisor',
                             account_ref='account-1', expires=1100, budget=50000,
                             credential_id=credential_id('secret'))
    row, _ = ledger.reserve(grant, actor='buyer', merchant='shop', workflow='advisor',
                            account_ref='account-1', key='one', symbol='BTC', amount=30000)
    return ledger, grant, row['id']


def dispatch(ledger, ident):
    ledger.begin_dispatch(ident, actor='buyer', merchant='shop', symbol='BTC', amount=30000,
                          credential_id=credential_id('secret'))
    ledger.require_review(ident, actor='buyer', merchant='shop', job_id=JOB)


def test_owned_recovery_after_restart_and_revocation_is_read_only(held_job):
    ledger, grant, ident = held_job
    dispatch(ledger, ident)
    ledger.revoke(grant, actor='buyer', merchant='shop')
    ledger = EscrowLedger(ledger.path, clock=lambda: 1200)  # Expired grants still need reconciliation.
    before = ledger.status(ident, actor='buyer', merchant='shop')
    request = Mock(side_effect=lambda *a, **k: response(encoded(costUsd='0.06')))
    client = AnjomanJobClient('secret', request=request)
    for _ in range(2):
        report = client.get_job_for_attempt(ledger, ident, actor='buyer', merchant='shop')
        assert report.job_id == JOB and report.cost_usd == Decimal('0.06')
    assert request.call_count == 2  # Reads are repeatable; never another POST.
    assert ledger.status(ident, actor='buyer', merchant='shop') == before
    with ledger.connect() as db:
        assert db.execute('SELECT held FROM anjoman_grants').fetchone()[0] == 30000
    with pytest.raises(PaymentRejected):
        ledger.cancel_reserved(ident, actor='buyer', merchant='shop')


@pytest.mark.parametrize('actor,merchant,key', [('other','shop','secret'),
    ('buyer','other','secret'), ('buyer','shop','rotated-secret')])
def test_cross_principal_or_credential_recovery_never_calls_http(held_job, actor, merchant, key):
    ledger, _, ident = held_job
    dispatch(ledger, ident)
    request = Mock()
    with pytest.raises(AuthorizationDenied):
        AnjomanJobClient(key, request=request).get_job_for_attempt(
            ledger, ident, actor=actor, merchant=merchant)
    request.assert_not_called()


@pytest.mark.parametrize('state', ['reserved', 'unknown_job'])
def test_undispatched_or_unknown_job_is_not_guessed(held_job, state):
    ledger, _, ident = held_job
    if state == 'unknown_job':
        ledger.begin_dispatch(ident, actor='buyer', merchant='shop', symbol='BTC', amount=30000,
                              credential_id=credential_id('secret'))
        ledger.require_review(ident, actor='buyer', merchant='shop')
    request = Mock()
    with pytest.raises(PaymentRejected):
        AnjomanJobClient('secret', request=request).get_job_for_attempt(
            ledger, ident, actor='buyer', merchant='shop')
    request.assert_not_called()


@pytest.mark.parametrize('array_count,allowed', [(31, True), (32, False)])
def test_explicit_container_depth_boundary(array_count, allowed):
    raw = (b'{"status":"complete","costUsd":0,"unknown":'
           + b'[' * array_count + b'0' + b']' * array_count + b'}')
    client = AnjomanJobClient('secret', request=Mock(return_value=response(raw)))
    if allowed:
        assert client.get_job(JOB).raw_response == raw
    else:
        with pytest.raises(JobLookupError):
            client.get_job(JOB)


@pytest.mark.parametrize('after_chunks', [False, True])
def test_read_deadline_is_checked_even_with_no_chunks(monkeypatch, after_chunks):
    from integrations.telegraph import anjoman_jobs
    clock = Mock(side_effect=[1000, 1011])
    monkeypatch.setattr(anjoman_jobs.time, 'monotonic', clock)
    reply = response(encoded())
    if after_chunks:
        reply.iter_content.return_value = iter([])
    with pytest.raises(JobLookupError, match='deadline'):
        AnjomanJobClient('secret', request=Mock(return_value=reply)).get_job(JOB)
    reply.close.assert_called_once()


@pytest.mark.parametrize('raw', [b'[]', b'{"status":false,"costUsd":0}',
    b'{"status":"not valid","costUsd":0}'])
def test_invalid_envelope_and_status(raw):
    with pytest.raises(JobLookupError):
        AnjomanJobClient('secret', request=Mock(return_value=response(raw))).get_job(JOB)


@pytest.mark.parametrize('answer', ['x' * 16384, '\U0001f600' * 4096, None])
def test_answer_byte_limit_is_inclusive(answer):
    report = AnjomanJobClient('secret', request=Mock(return_value=response(
        encoded(answer=answer, sources=[None] * 32)))).get_job(JOB)
    assert report.answer == answer and report.source_count == 32


def test_legacy_unbound_credential_never_grants_recovery(held_job):
    ledger, grant, ident = held_job
    dispatch(ledger, ident)
    with ledger.connect(True) as db:
        db.execute('UPDATE anjoman_grants SET credential_id=NULL WHERE id=?', (grant,))
    request = Mock()
    with pytest.raises(AuthorizationDenied):
        AnjomanJobClient('secret', request=request).get_job_for_attempt(
            ledger, ident, actor='buyer', merchant='shop')
    request.assert_not_called()
