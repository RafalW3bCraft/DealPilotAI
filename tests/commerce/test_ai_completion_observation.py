"""Synthetic SDK replies; provenance metadata never authorizes a purchase."""
from dataclasses import FrozenInstanceError, asdict
import hashlib
import json
from types import SimpleNamespace
from unittest.mock import Mock

import pytest

from ai.providers import complete


def reply(**changes):
    values = dict(id='chatcmpl-provider-1', model='reported-model',
                  usage=SimpleNamespace(prompt_tokens=20, completion_tokens=5, total_tokens=25),
                  choices=[SimpleNamespace(message=SimpleNamespace(content='{}'))])
    values.update(changes)
    return SimpleNamespace(**values)


def test_observer_gets_immutable_metadata_without_prompts():
    client = Mock()
    client.chat.completions.create.return_value = reply()
    seen = []
    assert complete(client, 'requested-model', [{'role': 'user', 'content': 'private request'}],
                    provider='featherless', observer=seen.append) == '{}'
    assert asdict(seen[0]) == dict(kind='provider-api-response', provider='featherless',
        requested_model='requested-model', reported_model='reported-model',
        response_id='chatcmpl-provider-1', usage=dict(prompt_tokens=20,
        completion_tokens=5, total_tokens=25), output_sha256=hashlib.sha256(b'{}').hexdigest())
    assert 'private request' not in json.dumps(asdict(seen[0]))
    with pytest.raises(FrozenInstanceError):
        seen[0].reported_model = 'forged'


def test_old_string_contract_and_missing_metadata_are_preserved():
    client = Mock()
    client.chat.completions.create.return_value = SimpleNamespace(
        choices=[SimpleNamespace(message=SimpleNamespace(content='{}'))])
    assert complete(client, 'model', []) == '{}'
    seen = []
    assert complete(client, 'model', [], observer=seen.append) == '{}'
    assert seen[0].reported_model is None and seen[0].response_id is None
    assert seen[0].usage is None


@pytest.mark.parametrize('changes', [
    {'id': 'x' * 201}, {'model': 'bad\nmodel'},
    {'usage': SimpleNamespace(prompt_tokens=True, completion_tokens=2, total_tokens=3)},
    {'usage': SimpleNamespace(prompt_tokens=2, completion_tokens=3, total_tokens=1)},
    {'usage': SimpleNamespace(prompt_tokens=10**100, completion_tokens=1, total_tokens=10**100)},
])
def test_untrusted_metadata_is_omitted(changes):
    client = Mock()
    client.chat.completions.create.return_value = reply(**changes)
    seen = []
    complete(client, 'model', [], observer=seen.append)
    field = 'response_id' if 'id' in changes else 'reported_model' if 'model' in changes else 'usage'
    assert getattr(seen[0], field) is None


def test_invalid_observer_is_rejected_before_sdk_call():
    client = Mock()
    with pytest.raises(ValueError):
        complete(client, 'model', [], observer='invalid')
    client.chat.completions.create.assert_not_called()


def test_observer_failure_does_not_retry():
    client = Mock()
    client.chat.completions.create.return_value = reply()
    observer = Mock(side_effect=RuntimeError('private sink unavailable'))
    with pytest.raises(RuntimeError):
        complete(client, 'model', [], observer=observer)
    assert client.chat.completions.create.call_count == 1
