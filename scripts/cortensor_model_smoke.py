"""Opt-in real OpenMinion model run with synthetic data and no payment tools.

Runs in a temporary SDK home. The real Featherless credential stays in a local
transport guard; the SDK receives a temporary loopback credential instead.
Other .env credentials are never loaded into the SDK runtime.
The SDK loop is limited to two steps. A loopback-only transport guard separately
caps upstream requests, including the SDK's planning/finalization requests.
"""
import argparse
import json
import os
from pathlib import Path
import secrets
import subprocess
import sys
import tempfile
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import httpx

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from integrations.cortensor.output import output_format


def bounded_config(config, model):
    """Constrain an official SDK-generated configuration before any model run."""
    config['providers']['openai'].update(
        api_key='', api_key_env='FEATHERLESS_API_KEY',
        base_url='https://api.featherless.ai/v1', model=model,
        max_tokens=1024, timeout_seconds=25, tool_call_strategy='hybrid')
    config['runtime'].update(provider_retry_max_attempts=1, agent_loop_max_steps=2,
        memory_enabled=False, memory_dynamic_retrieval_enabled=False,
        telemetry_enabled=False, mcp_servers=[], log_level='ERROR',
        debug_enabled=False, debug_api_enabled=False, debug_cli_enabled=False,
        debug_chat_enabled=False, debug_module_probes_enabled=False)
    config['runtime']['tool_selection'].update(validation_retry_max=0, max_tools_per_turn=1)
    config['security']['tool_policy'].update(max_calls_per_run=1, max_calls_per_tool=1)
    config['enabled_plugins'] = []
    return config


class InferenceGuard:
    """Local verification transport; never a public application endpoint."""
    MAX_REQUESTS = 6

    def __init__(self, key, model, *, client=None):
        self.key, self.model = key, model
        self.client_token = secrets.token_urlsafe(32)
        self.calls = 0
        self.response_shapes = []
        self.lock = threading.Lock()
        self.client = client or httpx.Client(timeout=25, follow_redirects=False)
        guard = self

        class Handler(BaseHTTPRequestHandler):
            def log_message(self, *args):
                pass

            def do_POST(self):
                status, body = guard.dispatch(self.path, self.headers.get('Authorization'),
                    self.headers.get('Content-Length'), self.rfile)
                self.send_response(status)
                self.send_header('Content-Type', 'application/json')
                self.send_header('Content-Length', str(len(body)))
                self.end_headers()
                self.wfile.write(body)

        self.server = ThreadingHTTPServer(('127.0.0.1', 0), Handler)
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)

    def dispatch(self, path, authorization, length, stream):
        error = b'{"error":{"message":"Bounded model transport rejected the request"}}'
        if authorization != 'Bearer ' + self.client_token or path != '/v1/chat/completions':
            return 403, error
        try:
            size = int(length)
            if not 0 < size <= 131072:
                return 413, error
            payload = json.loads(stream.read(size))
            if (not isinstance(payload, dict) or payload.get('model') != self.model
                    or type(payload.get('max_tokens')) is not int
                    or not 1 <= payload['max_tokens'] <= 1024 or payload.get('stream')
                    or ('max_completion_tokens' in payload and (
                        type(payload['max_completion_tokens']) is not int
                        or not 1 <= payload['max_completion_tokens'] <= 1024))
                    or any(name in payload and (type(payload[name]) is not int or payload[name] != 1)
                           for name in ('n', 'best_of'))):
                return 400, error
        except (ValueError, TypeError):
            return 400, error
        with self.lock:
            if self.calls >= self.MAX_REQUESTS:
                return 429, error
            self.calls += 1
        # The prompt's /no_think is only a soft request. Featherless documents
        # this transport option for Qwen3 templates. Do not alter SDK messages,
        # tool contracts or finalization signals to manufacture an answer.
        if self.model.startswith('Qwen/Qwen3'):
            payload['chat_template_kwargs'] = {'enable_thinking': False}
        try:
            response = self.client.post('https://api.featherless.ai/v1/chat/completions',
                headers={'Authorization': 'Bearer ' + self.key}, json=payload)
            if response.status_code != 200 or len(response.content) > 1048576:
                return 502, error
            # Fixed labels/counts only: no prompts, model text or reasoning in
            # evidence. The actual body reaches the SDK unchanged.
            try:
                choice = response.json()['choices'][0]
                message = choice['message']
                finish = choice.get('finish_reason')
                shape = {
                    'content_format': output_format(message.get('content')),
                    'native_tool_calls': min(len(message.get('tool_calls') or []), 64),
                    'finish_reason': finish if finish in {'stop', 'length', 'tool_calls'} else 'unknown',
                }
            except (ValueError, TypeError, KeyError, IndexError, AttributeError, RecursionError):
                shape = {'content_format': 'unrecognized-response'}
            with self.lock:
                self.response_shapes.append(shape)
            return 200, response.content
        except httpx.HTTPError:
            return 502, error

    def __enter__(self):
        self.thread.start()
        return self

    def __exit__(self, *args):
        self.server.shutdown()
        self.server.server_close()
        self.thread.join(timeout=5)
        self.client.close()


def child(config):
    import logging
    from importlib.metadata import version
    from decimal import Decimal
    from types import SimpleNamespace
    from integrations.cortensor.advisor import OpenMinionRunner, ProcurementAdvisor
    logging.disable(logging.CRITICAL)
    item = SimpleNamespace(sku='TEST-LAMP', title='Desk lamp', description='Reading desk lamp',
        price=Decimal('12.50'), currency='USD', stock=1, category='Lighting', active=True)

    class Catalog:
        def search_products(self, query, category=None, budget_max=None, limit=8):
            return [item] if budget_max is None or item.price <= budget_max else []

        def get_product(self, sku):
            return item if sku == item.sku else None

    model = json.loads(Path(config).read_text())['providers']['openai']['model']
    result = ProcurementAdvisor(Catalog(), OpenMinionRunner(config,
        non_thinking=model.startswith('Qwen/Qwen3')), 'featherless').advise(
        'A reading desk lamp below twenty dollars', '20.00')
    selected_sku = (result['selected'] or {}).get('sku')
    quote_total = (result['quote'] or {}).get('total')
    valid = (result['model_backed'] and selected_sku == item.sku
             and quote_total == '12.50' and bool(result.get('tool_trace')))
    text = result.get('sdk_text', '')
    # Diagnose format failures without exposing provider text or reasoning.
    print(json.dumps({'verified': bool(valid), 'sdk': 'openminion', 'sdk_version': version('openminion'),
        'provider': 'featherless', 'model_backed': result['model_backed'],
        'selected_sku': selected_sku, 'quote_total': quote_total,
        'runtime_note': result['runtime_note'], 'catalog_tool_observed': bool(result.get('tool_trace')),
        'output_format': output_format(text), 'output_characters': len(text),
        'sdk_diagnostics': result.get('sdk_diagnostics', {}),
        'environment': 'synthetic isolated catalog; real model API; no production writes or payments'}))
    return 0 if valid else 1


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--live', action='store_true')
    parser.add_argument('--env-file')
    # Internal child receives only the temporary config location, never a key argument.
    parser.add_argument('--child-config', help=argparse.SUPPRESS)
    args = parser.parse_args()
    if args.child_config:
        return child(args.child_config)
    if not args.live:
        parser.error('--live is required; a run consumes configured provider quota')
    from dotenv import dotenv_values
    values = dotenv_values(args.env_file) if args.env_file else {}
    key = os.environ.get('FEATHERLESS_API_KEY') or values.get('FEATHERLESS_API_KEY')
    model = os.environ.get('AI_MODEL') or values.get('AI_MODEL')
    if not key or not model:
        parser.error('Configure FEATHERLESS_API_KEY and AI_MODEL privately')
    with tempfile.TemporaryDirectory(prefix='dealpilot-cortensor-model-') as directory:
        env = {k: v for k, v in os.environ.items() if k in {'PATH', 'HOME', 'LANG', 'SSL_CERT_FILE'}}
        env.update(OPENMINION_HOME=directory, PYTHON_DOTENV_DISABLED='1')
        initialized = subprocess.run([sys.executable, '-m', 'openminion', 'config', 'init',
            '--provider', 'openai', '--storage-location', 'config'], env=env,
            cwd=directory, capture_output=True, timeout=30)
        if initialized.returncode:
            parser.error('OpenMinion initialization failed; install the pinned optional SDK')
        config = Path(directory) / '.openminion' / 'agents.json'
        with InferenceGuard(key, model) as guard:
            settings = bounded_config(json.loads(config.read_text()), model)
            settings['providers']['openai']['base_url'] = f'http://127.0.0.1:{guard.server.server_port}/v1'
            config.write_text(json.dumps(settings))
            # The real provider credential stays in the parent guard process.
            env['FEATHERLESS_API_KEY'] = guard.client_token
            try:
                run = subprocess.run([sys.executable, str(Path(__file__).resolve()),
                    '--child-config', str(config)], cwd=directory, env=env,
                    capture_output=True, text=True, timeout=90)
            except subprocess.TimeoutExpired:
                print(json.dumps({'verified': False, 'error': 'OpenMinion process deadline exceeded; no automatic retry',
                    'provider_requests': guard.calls}))
                return 1
        # SDK logs may contain provider text. Only emit our known summary schema.
        for line in reversed(run.stdout.splitlines()):
            try:
                result = json.loads(line)
            except ValueError:
                continue
            if isinstance(result, dict) and result.get('sdk') == 'openminion':
                result['model'] = model
                result['provider_requests'] = guard.calls
                result['maximum_provider_requests'] = guard.MAX_REQUESTS
                result['provider_response_shapes'] = guard.response_shapes
                print(json.dumps(result))
                return run.returncode
        print(json.dumps({'verified': False, 'error': 'SDK run did not return a verification summary'}))
        return 1


if __name__ == '__main__':
    raise SystemExit(main())
