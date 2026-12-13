"""Verification transport must cap actual HTTP calls, not just SDK loop steps."""
import io
import json

import httpx
import pytest

from scripts.cortensor_model_smoke import InferenceGuard


def test_withheld_recommendation_emits_a_failed_summary(tmp_path, monkeypatch, capsys):
    import logging
    from integrations.cortensor.advisor import ProcurementAdvisor
    from scripts.cortensor_model_smoke import child

    config = tmp_path / 'config.json'
    config.write_text(json.dumps({'providers': {'openai': {'model': 'unit-test'}}}))
    monkeypatch.setattr(logging, 'disable', lambda level: None)
    monkeypatch.setattr(ProcurementAdvisor, 'advise', lambda *args: {
        'model_backed': False, 'selected': None, 'quote': None, 'runtime_note': 'Catalog changed.',
    })
    # The child normally runs in the opt-in SDK profile. Stub its metadata in
    # this provider-free unit test so the default profile can exercise failures.
    import importlib.metadata
    monkeypatch.setattr(importlib.metadata, 'version', lambda name: 'test')
    assert child(config) == 1
    report = json.loads(capsys.readouterr().out)
    assert report['verified'] is False and report['model_backed'] is False
    assert report['quote_total'] is None and report['selected_sku'] is None


def test_upstream_calls_are_capped_and_real_key_is_not_the_sdk_credential():
    upstream = []
    def handler(request):
        upstream.append(request)
        return httpx.Response(200, json={'choices': []})
    client = httpx.Client(transport=httpx.MockTransport(handler))
    with InferenceGuard('synthetic-provider-secret', 'test-model', client=client) as guard:
        body = json.dumps({'model': 'test-model', 'max_tokens': 1024}).encode()
        for _ in range(6):
            status, _ = guard.dispatch('/v1/chat/completions', 'Bearer ' + guard.client_token,
                                       str(len(body)), io.BytesIO(body))
            assert status == 200
        assert guard.dispatch('/v1/chat/completions', 'Bearer ' + guard.client_token,
                              str(len(body)), io.BytesIO(body))[0] == 429
        assert len(upstream) == guard.calls == 6
        assert guard.client_token != guard.key
        assert all(r.headers['Authorization'] == 'Bearer synthetic-provider-secret' for r in upstream)
        assert all(str(r.url) == 'https://api.featherless.ai/v1/chat/completions' for r in upstream)


@pytest.mark.parametrize('path,valid_auth,payload', [
    ('/v1/chat/completions', False, {'model': 'test-model', 'max_tokens': 100}),
    ('/v1/other', True, {'model': 'test-model', 'max_tokens': 100}),
    ('/v1/chat/completions', True, {'model': 'other-model', 'max_tokens': 100}),
    ('/v1/chat/completions', True, {'model': 'test-model', 'max_tokens': 1025}),
    ('/v1/chat/completions', True, {'model': 'test-model', 'max_tokens': True}),
    ('/v1/chat/completions', True, {'model': 'test-model', 'max_tokens': 100, 'stream': True}),
    ('/v1/chat/completions', True, {'model': 'test-model', 'max_tokens': 100, 'max_completion_tokens': 1025}),
    ('/v1/chat/completions', True, {'model': 'test-model', 'max_tokens': 100, 'max_completion_tokens': True}),
    ('/v1/chat/completions', True, {'model': 'test-model', 'max_tokens': 100, 'n': 2}),
    ('/v1/chat/completions', True, {'model': 'test-model', 'max_tokens': 100, 'n': True}),
    ('/v1/chat/completions', True, {'model': 'test-model', 'max_tokens': 100, 'best_of': 10}),
])
def test_invalid_request_never_reaches_provider(path, valid_auth, payload):
    def forbidden(request):
        pytest.fail('Invalid request reached the provider')
    with InferenceGuard('synthetic-secret', 'test-model',
                        client=httpx.Client(transport=httpx.MockTransport(forbidden))) as guard:
        body = json.dumps(payload).encode()
        status, _ = guard.dispatch(path, 'Bearer ' + (guard.client_token if valid_auth else 'wrong'),
                                   str(len(body)), io.BytesIO(body))
        assert status in {400, 403} and guard.calls == 0


def test_qwen_transport_explicitly_disables_thinking_without_changing_sdk_messages():
    upstream = []
    def handler(request):
        upstream.append(json.loads(request.content))
        return httpx.Response(200, json={'choices': []})
    payload = {'model': 'Qwen/Qwen3.8-27B', 'max_tokens': 1024,
               'messages': [{'role': 'user', 'content': 'synthetic request'}],
               'chat_template_kwargs': {'enable_thinking': True}}
    with InferenceGuard('synthetic-secret', payload['model'],
                        client=httpx.Client(transport=httpx.MockTransport(handler))) as guard:
        body = json.dumps(payload).encode()
        status, _ = guard.dispatch('/v1/chat/completions', 'Bearer ' + guard.client_token,
                                  str(len(body)), io.BytesIO(body))
    assert status == 200
    assert upstream[0]['chat_template_kwargs'] == {'enable_thinking': False}
    assert upstream[0]['messages'] == payload['messages']
    assert upstream[0]['max_tokens'] == 1024


@pytest.mark.parametrize('text,expected', [
    ('', 'empty'),
    ('{"sku":"TEST-LAMP","reason":"Good"}', 'json-object'),
    ('[1]', 'other-json'),
    ('```json\n{"sku":"TEST-LAMP"}\n```', 'fenced-json'),
    ('<think>private thoughts</think>answer', 'thinking-markup'),
    ('Here is a choice: {"sku":"TEST-LAMP"}', 'contains-json'),
    ('Private arbitrary prose', 'non-json'),
    ('[' * 1500 + '0' + ']' * 1500, {'complex-json', 'other-json'}),
    ('x' * 8193, 'oversized'),
])
def test_diagnostics_emit_only_format_labels(text, expected):
    from integrations.cortensor.output import output_format
    assert output_format(text) in (expected if isinstance(expected, set) else {expected})


@pytest.mark.parametrize('content', ['private arbitrary content', '[' * 1500 + '0' + ']' * 1500])
def test_response_diagnostics_cannot_export_provider_reasoning_or_content(content, monkeypatch):
    # JSON depth limits vary by Python version. Inject only the inner-content
    # decoder failure; the real provider envelope and forwarded bytes still parse.
    if content.startswith('['):
        original = json.loads
        def decoder(value, *args, **kwargs):
            if value == content:
                raise RecursionError('Synthetic decoder depth failure')
            return original(value, *args, **kwargs)
        monkeypatch.setattr(json, 'loads', decoder)
    response = {'choices': [{'finish_reason': 'stop', 'message': {
        'content': content, 'reasoning_content': 'private thoughts'}}]}
    with InferenceGuard('synthetic-secret', 'test-model', client=httpx.Client(
            transport=httpx.MockTransport(lambda request: httpx.Response(200, json=response)))) as guard:
        body = json.dumps({'model': 'test-model', 'max_tokens': 100}).encode()
        status, raw = guard.dispatch('/v1/chat/completions', 'Bearer ' + guard.client_token,
                                    str(len(body)), io.BytesIO(body))
        assert status == 200 and json.loads(raw) == response
        expected = 'complex-json' if content.startswith('[') else 'non-json'
        assert guard.response_shapes == [{'content_format': expected,
            'native_tool_calls': 0, 'finish_reason': 'stop'}]
