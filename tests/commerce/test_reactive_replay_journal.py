from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace

import pytest

from integrations.reactive.callback_evidence import CallbackEvidence
from integrations.reactive.replay_journal import CallbackJournal, EventClaimError


@pytest.fixture
def event():
    return CallbackEvidence('0x' + '11' * 32, '0x' + '22' * 32, 1,
                            '0x' + '33' * 32, '0x' + '44' * 32, 100, 110, 12)


@pytest.fixture
def identity(event):
    return dict(chain_id=84532, contract='0x' + '55' * 20, event_id=event.event_id,
                actor='buyer', merchant='merchant')


def test_survives_restart_and_never_retries_an_uncertain_model_call(tmp_path, event, identity):
    path = tmp_path / 'claims.sqlite'
    journal = CallbackJournal(path)
    kwargs = {key: value for key, value in identity.items() if key != 'event_id'}
    assert journal.claim(event, **kwargs)
    restarted = CallbackJournal(path)
    assert restarted.status(**identity) == 'claimed'
    assert not restarted.claim(event, **kwargs)
    restarted.finish(**identity, success=False)
    assert restarted.status(**identity) == 'review'
    assert not restarted.claim(event, **kwargs)
    with pytest.raises(EventClaimError):
        restarted.finish(**identity, success=True)


def test_concurrent_delivery_claims_once(tmp_path, event, identity):
    journal = CallbackJournal(tmp_path / 'claims.sqlite')
    kwargs = {key: value for key, value in identity.items() if key != 'event_id'}
    with ThreadPoolExecutor(max_workers=8) as pool:
        results = list(pool.map(lambda _: journal.claim(event, **kwargs), range(8)))
    assert results.count(True) == 1
    assert results.count(False) == 7


def test_owner_and_changed_evidence_conflicts_are_rejected(tmp_path, event, identity):
    journal = CallbackJournal(tmp_path / 'claims.sqlite')
    kwargs = {key: value for key, value in identity.items() if key != 'event_id'}
    journal.claim(event, **kwargs)
    with pytest.raises(EventClaimError):
        journal.claim(replace(event, block_hash='0x' + '66' * 32), **kwargs)
    with pytest.raises(EventClaimError):
        journal.claim(event, **(kwargs | {'merchant': 'other'}))
    with pytest.raises(EventClaimError):
        journal.status(**(identity | {'actor': 'other'}))
    with pytest.raises(EventClaimError):
        journal.finish(**(identity | {'actor': 'other'}), success=True)
    with pytest.raises(EventClaimError):
        journal.claim(replace(event, tx_hash='0x' + '77' * 32), **kwargs)
    with pytest.raises(EventClaimError):
        journal.claim(replace(event, log_index=2), **kwargs)


def test_identifiers_normalized_and_overflow_rejected(tmp_path, event, identity):
    journal = CallbackJournal(tmp_path / 'claims.sqlite')
    kwargs = {key: value for key, value in identity.items() if key != 'event_id'}
    event = replace(event, event_id='0x' + 'ab' * 32)
    with pytest.raises(EventClaimError):
        journal.claim(replace(event, log_index=2**63), **kwargs)
    assert journal.claim(event, **kwargs)
    another = CallbackJournal(tmp_path / 'claims.sqlite')
    assert not another.claim(replace(event, event_id='0x' + event.event_id[2:].upper()), **kwargs)


def test_completed_event_and_invalid_data_fail_closed(tmp_path, event, identity):
    journal = CallbackJournal(tmp_path / 'claims.sqlite')
    kwargs = {key: value for key, value in identity.items() if key != 'event_id'}
    with pytest.raises(EventClaimError):
        journal.claim(replace(event, observed_cents=100), **kwargs)
    with pytest.raises(EventClaimError):
        journal.claim(event, **(kwargs | {'chain_id': 1}))
    assert journal.claim(event, **kwargs)
    journal.finish(**identity, success=True)
    assert journal.status(**identity) == 'completed'
    assert not journal.claim(event, **kwargs)
