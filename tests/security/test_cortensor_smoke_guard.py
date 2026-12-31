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
        return httpx.Response(200, json={'model': json.loads(request.content)['model'], 'choices': []})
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
        return httpx.Response(200, json={'model': json.loads(request.content)['model'], 'choices': []})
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
    response = {'model': 'test-model', 'choices': [{'finish_reason': 'stop', 'message': {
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


def test_local_run_never_sends_hosted_credentials_or_follows_redirects():
    def respond(request):
        assert str(request.url) == 'http://127.0.0.1:18943/v1/chat/completions'
        assert 'authorization' not in request.headers
        return httpx.Response(307, headers={'Location': 'https://example.invalid/'})

    with InferenceGuard(None, 'test-model', local_port=18943,
                        client=httpx.Client(transport=httpx.MockTransport(respond))) as guard:
        body = json.dumps({'model': 'test-model', 'max_tokens': 128}).encode()
        status, _ = guard.dispatch('/v1/chat/completions', 'Bearer ' + guard.client_token,
                                   str(len(body)), io.BytesIO(body))
        assert status == 502 and guard.calls == 1


@pytest.mark.parametrize('port', [0, 65536, True, '80/other', -1])
def test_local_inference_accepts_only_a_valid_numeric_port(port):
    with pytest.raises(ValueError):
        InferenceGuard(None, 'test-model', local_port=port)


def test_local_mode_refuses_a_provider_credential():
    with pytest.raises(ValueError):
        InferenceGuard('private', 'test-model', local_port=18943)


def test_timeout_stops_further_inference_and_reports_failure():
    def timeout(request):
        raise httpx.ReadTimeout('local inference exceeded deadline')

    with InferenceGuard(None, 'test-model', local_port=18943,
                        client=httpx.Client(transport=httpx.MockTransport(timeout))) as guard:
        body = json.dumps({'model': 'test-model', 'max_tokens': 128}).encode()
        for _ in range(2):
            status, _ = guard.dispatch('/v1/chat/completions', 'Bearer ' + guard.client_token,
                                       str(len(body)), io.BytesIO(body))
            assert status == 504
        assert guard.calls == 1 and guard.timed_out


@pytest.mark.parametrize('reported,outcome', [('test-model', 'matched'), ('other-model', 'different'), (None, 'missing')])
def test_response_model_must_match_without_leaking_provider_metadata(reported, outcome):
    def respond(request):
        return httpx.Response(200, json={'model': reported, 'choices': [
            {'message': {'content': 'private response'}, 'finish_reason': 'stop'}]})

    with InferenceGuard(None, 'test-model', local_port=18943,
                        client=httpx.Client(transport=httpx.MockTransport(respond))) as guard:
        body = json.dumps({'model': 'test-model', 'max_tokens': 128}).encode()
        status, raw = guard.dispatch('/v1/chat/completions', 'Bearer ' + guard.client_token,
                                    str(len(body)), io.BytesIO(body))
        assert guard.response_models == [outcome]
        if outcome == 'matched':
            assert status == 200 and len(guard.response_shapes) == 1
        else:
            assert status == 502 and not guard.response_shapes
            assert b'private response' not in raw and b'other-model' not in raw


@pytest.mark.parametrize('deadline', [0, 601, True, 1.5])
def test_invalid_sdk_deadline_is_rejected(deadline):
    from integrations.cortensor.advisor import OpenMinionRunner
    with pytest.raises(ValueError):
        OpenMinionRunner('test', timeout_seconds=deadline)


@pytest.mark.parametrize('arguments', [
    ['--local-port', '1234', '--local-model', 'test', '--env-file', 'unused'],
    ['--local-port', '1234'], ['--local-port', '0', '--local-model', 'test'],
    ['--local-port', '1234', '--local-model', 'test', '--live'],
    ['--child-config', 'untrusted'], ['--local-model', 'test', '--live'], ['--llama-cpp', '--live'],
])
def test_cli_rejects_ambiguous_profiles_before_initializing(arguments, monkeypatch):
    import sys
    from scripts.cortensor_model_smoke import main
    monkeypatch.setattr(sys, 'argv', ['smoke', *arguments])
    with pytest.raises(SystemExit) as exc:
        main()
    assert exc.value.code == 2


@pytest.mark.parametrize('calls,exit_code,expected', [(0, 0, 1), (1, 1, 1), (1, 0, 0)])
def test_local_cli_checks_transport_and_child_exit(monkeypatch, capsys, calls, exit_code, expected):
    import subprocess
    import sys
    from pathlib import Path
    from scripts.cortensor_model_smoke import main

    monkeypatch.setenv('FEATHERLESS_API_KEY', 'private-synthetic-test-value')
    monkeypatch.setattr(sys, 'argv', ['smoke', '--local-model', 'test-model', '--local-port', '18943'])
    original = InferenceGuard.__init__

    def local_guard(self, key, model, **options):
        assert key is None
        client = httpx.Client(transport=httpx.MockTransport(lambda request: httpx.Response(
            200, json={'model': 'test-model', 'choices': [{'message': {'content': '{}'}}]})))
        original(self, key, model, client=client, **options)

    def fake_run(command, **kwargs):
        directory = Path(kwargs['cwd'])
        env = kwargs['env']
        assert env['HOME'] == env['OPENMINION_HOME'] == str(directory)
        config = directory / '.openminion' / 'agents.json'
        if 'init' in command:
            assert 'FEATHERLESS_API_KEY' not in env
            config.parent.mkdir()
            config.write_text(json.dumps({'providers': {'openai': {}}, 'runtime': {'tool_selection': {}},
                                          'security': {'tool_policy': {}}}))
            return subprocess.CompletedProcess(command, 0)
        assert command[-2] == 'local' and env['FEATHERLESS_API_KEY'] != 'private-synthetic-test-value'
        provider = json.loads(config.read_text())['providers']['openai']
        assert provider['base_url'].startswith('http://127.0.0.1:')
        for _ in range(calls):
            response = httpx.post(provider['base_url'] + '/chat/completions', trust_env=False,
                                  headers={'Authorization': 'Bearer ' + env['FEATHERLESS_API_KEY']},
                                  json={'model': 'test-model', 'max_tokens': 128})
            assert response.status_code == 200
        Path(command[-1]).write_text(json.dumps({'verified': True, 'sdk': 'openminion'}))
        return subprocess.CompletedProcess(command, exit_code)

    monkeypatch.setattr(InferenceGuard, '__init__', local_guard)
    monkeypatch.setattr(subprocess, 'run', fake_run)
    assert main() == expected
    report = json.loads(capsys.readouterr().out)
    assert report['verified'] is (expected == 0)
    assert report['provider_requests'] == calls
    assert report['response_model_checks'] == ['matched'] * calls


@pytest.mark.parametrize('local,role,expected', [(True, 'user', 'required'), (True, 'tool', 'auto'),
                                                 (False, 'user', 'auto')])
def test_mandatory_first_catalog_call_only_applies_to_local_inference(local, role, expected):
    requests = []

    def respond(request):
        requests.append(json.loads(request.content))
        return httpx.Response(200, json={'model': 'test', 'choices': []})

    payload = {'model': 'test', 'messages': [{'role': role, 'content': 'sample'}], 'max_tokens': 50,
               'tools': [{'type': 'function', 'function': {'name': 'lookup_catalog'}}], 'tool_choice': 'auto'}
    with InferenceGuard(None if local else 'synthetic', 'test', local_port=18943 if local else None,
                        client=httpx.Client(transport=httpx.MockTransport(respond))) as guard:
        body = json.dumps(payload).encode()
        guard.dispatch('/v1/chat/completions', 'Bearer ' + guard.client_token, str(len(body)), io.BytesIO(body))
    updates = {'parallel_tool_calls': False} if expected == 'required' else {}
    assert requests == [{**payload, 'tool_choice': expected, **updates}]


def test_grammar_keeps_outcomes_open_and_never_supplies_product_or_price():
    from scripts.cortensor_model_smoke import ANSWER_GRAMMAR, local_decoding

    prompt = [{'role': 'system', 'content': 'Return finalization_status'}]
    body = {'messages': prompt}
    local_decoding(body, llama_cpp=True)
    assert body['grammar'] == ANSWER_GRAMMAR
    assert all(value in ANSWER_GRAMMAR for value in ('final_answer', 'incomplete', 'blocked'))
    assert 'TEST-LAMP' not in ANSWER_GRAMMAR and '12.50' not in ANSWER_GRAMMAR
    assert body['messages'] == prompt
    judge = {'messages': prompt, 'tools': [{'function': {'name': 'submit_output'}}]}
    local_decoding(judge, llama_cpp=True)
    assert 'grammar' not in judge and 'tool_choice' not in judge


def test_llama_catalog_schema_keeps_required_request_and_disables_optional_task_edits():
    from scripts.cortensor_model_smoke import local_decoding

    schema = {'properties': {'request': {'type': 'string'}, 'task_update': {}}, 'required': ['request']}
    body = {'tools': [{'function': {'name': 'lookup_catalog', 'parameters': schema}}]}
    local_decoding(body, llama_cpp=True)
    assert schema == {'properties': {'request': {'type': 'string', 'maxLength': 96}}, 'required': ['request']}
    assert body['parallel_tool_calls'] is False and body['tool_choice'] == 'required'


def test_llama_text_tool_decoding_is_first_call_only_and_does_not_choose_the_tool():
    from scripts.cortensor_model_smoke import ANSWER_GRAMMAR, TOOL_GRAMMAR, local_decoding

    message = {'role': 'user', 'content': 'Use lookup_catalog to retrieve the approved catalog. finalization_status'}
    first = {'messages': [message]}
    local_decoding(first, llama_cpp=True, initial=True)
    assert first == {'messages': [message], 'grammar': TOOL_GRAMMAR}
    assert all(value not in TOOL_GRAMMAR for value in ('lookup_catalog', 'TEST-LAMP', '12.50', 'final_answer'))
    later = {'messages': [message]}
    local_decoding(later, llama_cpp=True, initial=False)
    assert later['grammar'] == ANSWER_GRAMMAR
    other = {'messages': [{'role': 'user', 'content': 'Unrelated task'}]}
    local_decoding(other, llama_cpp=True, initial=True)
    assert 'grammar' not in other
    plain = {'messages': [message]}
    local_decoding(plain, llama_cpp=False, initial=True)
    assert 'grammar' not in plain


def test_llama_finalization_reminder_contains_no_answer_and_allows_abstention():
    from scripts.cortensor_model_smoke import local_decoding

    task = [{'role': 'system', 'content': 'Return finalization_status'},
            {'role': 'user', 'content': 'Tool evidence already gathered: private-sample-data'}]
    payload = {'messages': task.copy()}
    local_decoding(payload, llama_cpp=True)
    assert payload['messages'][:-1] == task
    reminder = payload['messages'][-1]['content']
    assert 'exact sku' in reminder and 'blocked' in reminder
    assert all(value not in reminder for value in ('private-sample-data', 'TEST-LAMP', '12.50', 'final_answer'))
    for options in ({'tools': [{'function': {'name': 'submit_output'}}]}, {}):
        plain = {'messages': task.copy(), **options}
        local_decoding(plain, llama_cpp=bool(options))
        assert plain['messages'] == task and 'grammar' not in plain
