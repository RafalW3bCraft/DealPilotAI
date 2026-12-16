"""Offline cross-check of two restricted, operator-normalized Terminal 3 extracts.

No network, credential loading, eligibility inference or source authentication.
See docs/hackathon-mania/submissions/terminal3/MEASUREMENT.md for input contracts.
"""
import argparse
from collections import defaultdict
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import re
import stat
import sys
import time


_COMMON = {'request_id', 'subject_hmac', 'deployment_digest', 'evidence_digest', 'charged'}
_APPLICATION = _COMMON | {'commitment', 'cohort', 'measurement_consent', 'outcome', 'reserved',
                          'consented_at', 'claimed_at', 'recorded_at', 'expires_at'}
_PROVIDER = _COMMON | {'activity_digest', 'operation', 'executed_at'}
_HEX = re.compile('[a-f0-9]{64}')
_MAX_CREDITS = 2**63 - 1


def _require(ok):
    if not ok:
        raise ValueError('Invalid or inconsistent adoption evidence')


def _digest(value):
    return isinstance(value, str) and _HEX.fullmatch(value) is not None


def _number(value):
    return type(value) is int and 0 <= value <= _MAX_CREDITS


def _index(rows, fields, deployment):
    records = {}
    for row in rows:
        _require(type(row) is dict and row.keys() == fields)
        key = row['request_id']
        _require(isinstance(key, str) and re.fullmatch('[a-f0-9]{32}', key))
        _require(row['deployment_digest'] == deployment and _digest(row['subject_hmac'])
                 and _digest(row['evidence_digest']) and _number(row['charged']))
        if fields == _APPLICATION:
            _require(_digest(row['commitment']) and type(row['measurement_consent']) is bool
                     and row['cohort'] in ('external', 'staff', 'qa', 'automated', 'synthetic')
                     and row['outcome'] in ('completed', 'withheld')
                     and _number(row['reserved']) and row['reserved'] > 0 and row['charged'] <= row['reserved']
                     and all(_number(row[k]) for k in ('consented_at', 'claimed_at', 'recorded_at', 'expires_at')))
        else:
            _require(_digest(row['activity_digest']) and row['operation'] == 'check'
                     and _number(row['executed_at']))
        # Validate types before deduplicating. In Python, True == 1 == 1.0.
        _require(records.setdefault(key, row) == row)
    return records


def reconcile(application, provider, *, start, end, deployment_digest):
    """Return aggregate candidates only. Any evidence conflict invalidates the entire run."""
    _require(_number(start) and _number(end) and start < end <= int(time.time()) and _digest(deployment_digest))
    app = _index(application, _APPLICATION, deployment_digest)
    events = _index(provider, _PROVIDER, deployment_digest)
    _require(app.keys() == events.keys())
    for rows, key in [(app, 'commitment'), (app, 'evidence_digest'), (events, 'activity_digest')]:
        _require(len({row[key] for row in rows.values()}) == len(rows))

    days = defaultdict(set)
    checks = credits = 0
    for key, row in app.items():
        event = events[key]
        _require(all(row[field] == event[field] for field in _COMMON))
        when = event['executed_at']
        _require(0 < row['consented_at'] <= row['claimed_at'] <= when <= row['recorded_at']
                 and when < row['expires_at'] <= row['consented_at'] + 3600)
        if row['outcome'] == 'withheld':
            continue
        _require(row['recorded_at'] < row['expires_at'])
        if (row['cohort'] != 'external' or not row['measurement_consent']
                or not start <= when < end or row['recorded_at'] >= end):
            continue
        days[row['subject_hmac']].add(when // 86400)
        checks += 1
        credits += event['charged']

    return {
        'status': 'review_required' if checks else 'unmeasured',
        'source_authentication': 'not_verified_by_tool',
        'publishable': False,
        'start_utc_seconds': start,
        'end_utc_seconds_exclusive': end,
        'aggregate': {
            'distinct_participants': len(days),
            'returning_participants': sum(len(values) > 1 for values in days.values()),
            'completed_checks': checks, 'credit_units': credits,
        } if checks else None,
    }


def _unique(pairs):
    obj = dict(pairs)
    _require(len(pairs) == len(obj))
    return obj


def _rows(name):
    path = Path(name)
    _require(not path.resolve().is_relative_to(Path(__file__).resolve().parents[1]))
    with os.fdopen(os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK), 'rb') as file:
        info = os.fstat(file.fileno())
        _require(stat.S_ISREG(info.st_mode) and info.st_uid == os.geteuid()
                 and not info.st_mode & 0o077 and info.st_nlink == 1)
        total = 0
        while raw := file.readline(4097):
            total += len(raw)
            _require(len(raw) <= 4096 and total <= 8 * 1024 * 1024)
            yield json.loads(raw.decode('utf-8'), object_pairs_hook=_unique)


def _utc(text):
    instant = datetime.strptime(text, '%Y-%m-%dT%H:%M:%SZ').replace(tzinfo=timezone.utc)
    _require(instant.strftime('%Y-%m-%dT%H:%M:%SZ') == text)
    return int(instant.timestamp())


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False, exit_on_error=False)
    for key in ('application', 'provider', 'deployment-digest', 'start', 'end'):
        parser.add_argument('--'+key, required=True)
    try:
        args, extra = parser.parse_known_args(argv)
        _require(not extra)
        result = reconcile(_rows(args.application), _rows(args.provider), start=_utc(args.start),
                           end=_utc(args.end), deployment_digest=args.deployment_digest)
    except (OSError, ValueError, OverflowError, RecursionError, argparse.ArgumentError):
        print('No report. Check input restrictions, format, period and one-to-one evidence matches.', file=sys.stderr)
        return 1
    print(json.dumps(result, sort_keys=True))
    return 0 if result['aggregate'] else 2


if __name__ == '__main__':
    raise SystemExit(main())
