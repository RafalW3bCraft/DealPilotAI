"""Synthetic input only. No account, provider, production data or participant evidence."""
import json
from datetime import datetime, timezone

import pytest

from scripts import terminal3_adoption as report

START = int(datetime(2026, 1, 1, tzinfo=timezone.utc).timestamp())
DEPLOYMENT = 'd' * 64


def check(n=1, participant=1, day=0):
    when = START + day * 86400 + 60
    common = dict(request_id=f'{n:032x}', subject_hmac=f'{participant:064x}',
                  deployment_digest=DEPLOYMENT, evidence_digest=f'{n:064x}', charged=2)
    app = dict(common, commitment=f'{n+10:064x}', cohort='external', measurement_consent=True,
               outcome='completed', reserved=3, consented_at=when-10, claimed_at=when-5,
               recorded_at=when+2, expires_at=when+180)
    event = dict(common, operation='check', executed_at=when, activity_digest=f'{n+20:064x}')
    return app, event


def reconcile(*pairs):
    return report.reconcile([app for app, _ in pairs], [event for _, event in pairs],
                            start=START, end=START+3*86400, deployment_digest=DEPLOYMENT)


def test_counts_external_days_distinct_people_and_zero_cost_without_leaking_identifiers():
    first = check()
    free = check(2, day=1)
    for row in free:
        row['charged'] = 0
    data = reconcile(first, check(3, 2), check(4, 2), free, first)
    assert data['aggregate'] == dict(distinct_participants=2, returning_participants=1,
                                     completed_checks=4, credit_units=6)
    assert data['publishable'] is False and data['source_authentication'] == 'not_verified_by_tool'
    for field in ['request_id', 'subject_hmac', 'commitment', 'activity_digest', 'evidence_digest']:
        assert field not in json.dumps(data)
    assert first[0]['subject_hmac'] not in json.dumps(data)


@pytest.mark.parametrize('change', [
    {'measurement_consent': False}, {'cohort': 'staff'}, {'cohort': 'automated'}, {'cohort': 'qa'},
    {'cohort': 'synthetic'}, {'outcome': 'withheld'},
])
def test_internal_and_ineligible_rows_are_never_counted(change):
    a, b = check()
    a.update(change)
    assert reconcile((a, b))['aggregate'] is None
    assert reconcile((a, b), check(2, participant=2))['aggregate']['completed_checks'] == 1


def test_empty_and_out_of_period_are_unmeasured():
    for data in [reconcile(), reconcile(check(day=-1), check(2, day=3))]:
        assert data['aggregate'] is None and data['status'] == 'unmeasured'


@pytest.mark.parametrize('side,change', [
    (0, {'cohort': 'unknown'}), (0, {'reserved': 1}), (0, {'measurement_consent': 1}),
    (0, {'extra': 'not allowed'}), (0, {'claimed_at': START+65}),
    (0, {'expires_at': START+62}), (0, {'expires_at': START+3700}),
    (1, {'request_id': '1'*32}), (1, {'deployment_digest': '1'*64}),
    (1, {'operation': 'store'}), (1, {'executed_at': START+63}),
    (1, {'executed_at': START+53}), (1, {'subject_hmac': 'a'*64}),
    (1, {'charged': 1}), (1, {'charged': 2.0}), (1, {'charged': -1}),
    (1, {'evidence_digest': 'a'*64}), (1, {'subject_hmac': 'did:t3n:' + 'c'*40}),
])
def test_no_partial_totals_on_bad_or_conflicting_evidence(side, change):
    bad = check(2)
    bad[side].update(change)
    with pytest.raises(ValueError):
        reconcile(check(), bad)


@pytest.mark.parametrize('side,field', [(1, 'activity_digest'), (0, 'commitment'), (0, 'evidence_digest')])
def test_cannot_count_the_same_proof_or_quote_under_another_request(side, field):
    a, b = check(), check(2)
    b[side][field] = a[side][field]
    if field == 'evidence_digest':
        b[1][field] = b[0][field]
    with pytest.raises(ValueError):
        reconcile(a, b)


def test_contradictory_retries_are_rejected():
    first = check()
    changed = check()
    changed[0]['measurement_consent'] = False
    with pytest.raises(ValueError):
        reconcile(first, changed)


def test_cli_handles_private_normalized_extracts_offline_and_rejects_missing_source(tmp_path, capsys):
    files = [tmp_path / name for name in ('restricted-app', 'restricted-provider')]
    for path, row in zip(files, check()):
        path.write_text(json.dumps(row)+'\n')
        path.chmod(0o600)
    args = ['--application', str(files[0]), '--provider', str(files[1]),
            '--deployment-digest', DEPLOYMENT, '--start', '2026-01-01T00:00:00Z',
            '--end', '2026-01-02T00:00:00Z']
    assert report.main(args) == 0
    assert json.loads(capsys.readouterr().out)['aggregate']['completed_checks'] == 1
    files[1].chmod(0o644)
    assert report.main(args) != 0
    files[1].chmod(0o600)
    assert report.main(args[:-1]+['2025-01-02T00:00:00Z']) != 0
    files[1].write_text('')
    assert report.main(args) != 0
    files[1].write_text('{"what":"private text","what":2}\n')
    assert report.main(args) != 0
    files[1].unlink()
    files[1].symlink_to(files[0])
    assert report.main(args) != 0
    files[1].unlink()
    assert report.main(args) != 0
    files[0].write_text('')
    files[1].write_text('')
    files[1].chmod(0o600)
    assert report.main(args) != 0
    captured = capsys.readouterr()
    assert 'private text' not in captured.err and str(tmp_path) not in captured.err
    assert json.loads(captured.out)['aggregate'] is None


def test_execution_and_release_must_both_fit_the_period():
    app, event = check()
    result = report.reconcile([app], [event], start=event['executed_at'], end=app['recorded_at'],
                              deployment_digest=DEPLOYMENT)
    assert result['aggregate'] is None
    result = report.reconcile([app], [event], start=event['executed_at'], end=app['recorded_at'] + 1,
                              deployment_digest=DEPLOYMENT)
    assert result['aggregate']['completed_checks'] == 1


def test_private_extract_rejects_oversized_rows_and_unexpected_arguments(tmp_path, capsys):
    target = tmp_path / 'test.jsonl'
    target.write_bytes(b' ' * 4097 + b'{}')
    target.chmod(0o600)
    with pytest.raises(ValueError):
        list(report._rows(target))
    with pytest.raises(ValueError):
        list(report._rows(report.__file__))
    assert report.main(['--application', 'unused', '--provider', 'unused', '--deployment-digest', DEPLOYMENT,
                        '--start', '2026-01-01T00:00:00Z', '--end', '2026-01-03T00:00:00Z',
                        '--unexpected', 'sensitive-text']) == 1
    output = capsys.readouterr()
    assert output.out == '' and 'sensitive-text' not in output.err
