"""Verification transport must cap actual HTTP calls, not just SDK loop steps."""
import io
import json

import httpx
import pytest

from scripts.cortensor_model_smoke import InferenceGuard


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
