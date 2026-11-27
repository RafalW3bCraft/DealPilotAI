"""Actual optional SDK with a local HTTP provider double, never paid evidence."""
import json
import os
from pathlib import Path
import subprocess
import sys
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import pytest

from integrations.cortensor.advisor import OpenMinionRunner
from scripts.cortensor_model_smoke import bounded_config


@pytest.mark.parametrize('typed_finalization', [False, True])
@pytest.mark.parametrize('tool_encoding', ['native', 'fallback'])
def test_sdk_catalog_tool_and_bounded_native_provider_loop(tmp_path, monkeypatch, typed_finalization, tool_encoding):
    pytest.importorskip('openminion')
    calls = []

    class Provider(BaseHTTPRequestHandler):
        def log_message(self, *args):
            pass

        def do_POST(self):
            payload = json.loads(self.rfile.read(int(self.headers['Content-Length'])))
            calls.append(payload)
            tools = payload.get('tools', [])
            if len(calls) == 1 and tools:
                message = {'role': 'assistant', 'content': None, 'tool_calls': [{
                    'id': 'call_test_lookup', 'type': 'function', 'function': {
                        'name': tools[0]['function']['name'],
                        'arguments': json.dumps({'request': 'desk lamp'})}}]}
                if tool_encoding == 'fallback':
                    message = {'role': 'assistant', 'content': json.dumps({'tool_calls': [{
                        'name': tools[0]['function']['name'], 'arguments': {'request': 'desk lamp'}}]})}
            else:
                message = {'role': 'assistant', 'content': '{"sku":"TEST-LAMP","reason":"Within the budget"}'}
                if typed_finalization:
                    message['content'] += '\n<finalization_status>{"status":"final_answer",' \
                        '"reasoning":"","remaining_work":"","blocking_reason":""}</finalization_status>'
            body = json.dumps({'id': 'synthetic-provider-response', 'object': 'chat.completion',
                'model': 'synthetic-test-model', 'choices': [{'index': 0, 'message': message,
                'finish_reason': 'tool_calls' if message.get('tool_calls') else 'stop'}]}).encode()
            self.send_response(200)
            self.send_header('Content-Type', 'application/json')
            self.send_header('Content-Length', str(len(body)))
            self.end_headers()
            self.wfile.write(body)

    server = ThreadingHTTPServer(('127.0.0.1', 0), Provider)
    worker = threading.Thread(target=server.serve_forever, daemon=True)
    worker.start()
    home = tmp_path / 'sdk-home'
    home.mkdir()
    monkeypatch.setenv('OPENMINION_HOME', str(home))
    monkeypatch.setenv('FEATHERLESS_API_KEY', 'synthetic-sdk-test-key')
    initialized = subprocess.run([sys.executable, '-m', 'openminion', 'config', 'init',
        '--provider', 'openai', '--storage-location', 'config'], cwd=tmp_path,
        env=os.environ.copy(), check=True, capture_output=True, text=True)
    config_path = home / '.openminion' / 'agents.json'
    assert config_path.is_file(), initialized.stderr
    config = bounded_config(json.loads(config_path.read_text()), 'synthetic-test-model')
    config['providers']['openai']['base_url'] = f'http://127.0.0.1:{server.server_port}/v1'
    config_path.write_text(json.dumps(config))
    try:
        result = OpenMinionRunner(str(config_path))('desk lamp', [
            {'sku': 'TEST-LAMP', 'price': '12.50', 'currency': 'USD'}])
        if typed_finalization:
            assert json.loads(result['text'])['sku'] == 'TEST-LAMP', result['sdk_diagnostics']
        else:
            # The SDK can supply a valid-looking body despite incomplete
            # finalization. That is not a successfully completed recommendation.
            assert result['text'] == '', result['sdk_diagnostics']
            assert result['sdk_diagnostics']['finalization_status'] in {'incomplete', 'blocked'} \
                or result['sdk_diagnostics']['termination_reason'] != 'unknown'
        assert result['tool_calls']
        assert set(result['sdk_diagnostics']) == {'run_state', 'termination_reason', 'finalization_status'}
        assert any('finalization_status' in str(call.get('messages', [])) for call in calls)
        # SDK planning/finalization calls are separate from its loop-step budget.
        assert len(calls) <= 6
        assert all(call['max_tokens'] == 1024 for call in calls)
    finally:
        server.shutdown()
        server.server_close()
        worker.join(timeout=5)
