"""Opt-in real OpenMinion model run with synthetic data and no payment tools.

Use --local-port and --local-model with an already running, trusted OpenAI-compatible
loopback server, or --live with a Featherless account (consumes provider quota).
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


# llama.cpp constrains syntax at decoding time. The model supplies the SKU,
# reason and completion state. All three OpenMinion outcomes remain possible.
ANSWER_GRAMMAR = r'''
root ::= "{\"sku\":\"" sku "\",\"reason\":\"" reason "\"}" "\n<finalization_status>{\"status\":\"" status "\",\"reasoning\":\"\",\"remaining_work\":\"" detail "\",\"blocking_reason\":\"" detail "\"}</finalization_status>"
sku ::= [a-zA-Z0-9_.-]{1,48}
reason ::= [^"\\\x00-\x1f]{1,128}
detail ::= [^"\\\x00-\x1f]{0,80}
status ::= "final_answer" | "incomplete" | "blocked"
'''.strip()


TOOL_GRAMMAR = r'''
root ::= "{\"tool_calls\":[{\"name\":\"" name "\",\"arguments\":{\"request\":\"" request "\"}}]}"
name ::= [a-zA-Z0-9_]{1,40}
request ::= [^"\\\x00-\x1f]{1,80}
'''.strip()


def local_decoding(payload, *, llama_cpp, initial=False):
    """Restrict the one catalog tool. Leave SDK evaluation tools alone."""
    tools = payload.get('tools') or []
    messages = payload.get('messages') or []
    if (initial and llama_cpp and not tools and messages and messages[-1].get('role') == 'user'
            and str(messages[-1].get('content')).startswith('Use lookup_catalog to retrieve')):
        # OpenMinion fallback encoding uses JSON text. Require its envelope,
        # leaving the model to generate both the tool name and the request.
        payload['grammar'] = TOOL_GRAMMAR
        return
    if len(tools) == 1 and tools[0].get('function', {}).get('name') == 'lookup_catalog':
        if not any(message.get('role') == 'tool' for message in payload.get('messages', [])):
            payload.update(tool_choice='required', parallel_tool_calls=False)
            if llama_cpp:
                # Exclude the SDK's optional task-management argument in this
                # read-only workflow. No change to the registered tool or result.
                schema = tools[0]['function']['parameters']
                schema['properties'].pop('task_update', None)
                schema['properties']['request']['maxLength'] = 96
    elif llama_cpp and not tools and any(
            'finalization_status' in str(message.get('content')) for message in payload.get('messages', [])):
        payload['grammar'] = ANSWER_GRAMMAR
        if messages[-1].get('role') != 'user':
            return
        # The SDK embeds catalog data in a nested JSON string. A short local
        # format reminder helps small models copy identifiers without guesses.
        payload['messages'] = [*messages, {
            'role': 'user',
            'content': 'Read the lookup_catalog result above. Copy the exact sku field of the best matching item, '
                       'preserving case and punctuation. Return {"sku":"...","reason":"..."} followed by '
                       'finalization_status. If no match, use NONE and blocked. /no_think',
        }]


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

    def __init__(self, key, model, *, client=None, local_port=None, llama_cpp=False):
        self.llama_cpp = llama_cpp
        if local_port is not None:
            if type(local_port) is not int or not 1 <= local_port <= 65535 or key is not None:
                raise ValueError('Local inference requires a valid port and no hosted key')
            self.endpoint = f'http://127.0.0.1:{local_port}/v1/chat/completions'
        else:
            self.endpoint = 'https://api.featherless.ai/v1/chat/completions'
        self.key, self.model = key, model
        self.local = local_port is not None
        self.timed_out = False
        self.client_token = secrets.token_urlsafe(32)
        self.calls = 0
        self.response_shapes = []
        self.response_models = []
        self.lock = threading.Lock()
        self.client = client or httpx.Client(timeout=235 if local_port else 25,
                                             follow_redirects=False, trust_env=False)
        guard = self

        class Handler(BaseHTTPRequestHandler):
            def log_message(self, *args):
                pass

            def do_POST(self):
                status, body = guard.dispatch(self.path, self.headers.get('Authorization'),
                    self.headers.get('Content-Length'), self.rfile)
                try:
                    self.send_response(status)
                    self.send_header('Content-Type', 'application/json')
                    self.send_header('Content-Length', str(len(body)))
                    self.end_headers()
                    self.wfile.write(body)
                except (BrokenPipeError, ConnectionResetError):
                    # SDK canceled the turn. Never replay a disconnected request.
                    with guard.lock:
                        guard.timed_out = True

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
        except (ValueError, TypeError, RecursionError):
            return 400, error
        with self.lock:
            if self.timed_out:
                return 504, error
            if self.calls >= self.MAX_REQUESTS:
                return 429, error
            self.calls += 1
            initial = self.calls == 1
        # The prompt's /no_think is only a soft request. Featherless documents
        # this transport option for Qwen3 templates. The local profile adds
        # formatting instructions only. Responses reach the SDK unchanged.
        if self.model.startswith('Qwen/Qwen3'):
            payload['chat_template_kwargs'] = {'enable_thinking': False}
        if self.local:
            try:
                local_decoding(payload, llama_cpp=self.llama_cpp, initial=initial)
            except (AttributeError, KeyError, IndexError, TypeError):
                return 400, error
        try:
            headers = {'Authorization': 'Bearer ' + self.key} if self.key else {}
            response = self.client.post(self.endpoint, headers=headers, json=payload)
            if response.status_code != 200 or len(response.content) > 1048576:
                return 502, error
            # Fixed labels/counts only: no prompts, model text or reasoning in
            # evidence. The actual body reaches the SDK unchanged.
            try:
                envelope = response.json()
                reported = envelope.get('model')
                match = 'missing' if not reported else ('matched' if reported == self.model else 'different')
                with self.lock:
                    self.response_models.append(match)
                if match != 'matched':
                    return 502, error
                choice = envelope['choices'][0]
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
        except httpx.TimeoutException:
            with self.lock:
                self.timed_out = True
            return 504, error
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


def child(config, *, local=False, report_path=None):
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
    provider = 'local-openai-compatible' if local else 'featherless'
    result = ProcurementAdvisor(Catalog(), OpenMinionRunner(config,
        timeout_seconds=600 if local else 45, non_thinking=model.startswith('Qwen/Qwen3')), provider).advise(
        'A reading desk lamp below twenty dollars', '20.00')
    selected_sku = (result['selected'] or {}).get('sku')
    quote_total = (result['quote'] or {}).get('total')
    valid = (result['model_backed'] and selected_sku == item.sku
             and quote_total == '12.50' and bool(result.get('tool_trace')))
    text = result.get('sdk_text', '')
    # Diagnose format failures without exposing provider text or reasoning.
    report = json.dumps({'verified': bool(valid), 'sdk': 'openminion', 'sdk_version': version('openminion'),
        'provider': provider, 'model_backed': result['model_backed'],
        'selected_sku': selected_sku, 'quote_total': quote_total,
        'runtime_note': result['runtime_note'], 'catalog_tool_observed': bool(result.get('tool_trace')),
        'output_format': output_format(text), 'output_characters': len(text),
        'sdk_diagnostics': result.get('sdk_diagnostics', {}),
        'environment': 'synthetic isolated catalog; no production writes or payments'})
    if report_path is None:
        print(report)
    else:
        Path(report_path).write_text(report, encoding='utf-8')
    return 0 if valid else 1


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument('--live', action='store_true')
    mode.add_argument('--local-port', type=int, help='OpenAI-compatible model on 127.0.0.1 only')
    parser.add_argument('--local-model', help='Exact model served on the local port')
    parser.add_argument('--llama-cpp', action='store_true', help='Use llama.cpp grammar for local structured output')
    parser.add_argument('--env-file')
    # Internal child receives only the temporary config location, never a key argument.
    args = parser.parse_args()
    local = args.local_port is not None
    if local:
        if args.env_file or not 1 <= args.local_port <= 65535 or not (args.local_model or '').strip():
            parser.error('Specify --local-port 1..65535 and --local-model without --env-file')
        key, model = None, args.local_model
    else:
        if not args.live or args.local_model or args.llama_cpp:
            parser.error('Choose --local-port with --local-model, or --live for hosted inference')
        from dotenv import dotenv_values
        values = dotenv_values(args.env_file) if args.env_file else {}
        key = os.environ.get('FEATHERLESS_API_KEY') or values.get('FEATHERLESS_API_KEY')
        model = os.environ.get('AI_MODEL') or values.get('AI_MODEL')
        if not key or not model:
            parser.error('Configure FEATHERLESS_API_KEY and AI_MODEL privately')
    with tempfile.TemporaryDirectory(prefix='dealpilot-cortensor-model-') as directory:
        env = {k: v for k, v in os.environ.items() if k in {'PATH', 'HOME', 'LANG', 'SSL_CERT_FILE'}}
        env.update(HOME=directory, OPENMINION_HOME=directory, PYTHON_DOTENV_DISABLED='1')
        try:
            initialized = subprocess.run([sys.executable, '-m', 'openminion', 'config', 'init',
                '--provider', 'openai', '--storage-location', 'config'], env=env,
                cwd=directory, capture_output=True, timeout=30)
        except subprocess.TimeoutExpired:
            parser.error('OpenMinion configuration timed out after 30 seconds')
        if initialized.returncode:
            parser.error('OpenMinion initialization failed; install the pinned optional SDK')
        config = Path(directory) / '.openminion' / 'agents.json'
        with InferenceGuard(key, model, local_port=args.local_port, llama_cpp=args.llama_cpp) as guard:
            settings = bounded_config(json.loads(config.read_text()), model)
            if local:
                settings['providers']['openai']['timeout_seconds'] = 245
                if args.llama_cpp:
                    settings['providers']['openai']['tool_call_strategy'] = 'fallback'
            settings['providers']['openai']['base_url'] = f'http://127.0.0.1:{guard.server.server_port}/v1'
            config.write_text(json.dumps(settings))
            # The real provider credential stays in the parent guard process.
            env['FEATHERLESS_API_KEY'] = guard.client_token
            try:
                # Read only the child-generated file. SDK log lines are never parsed as evidence.
                report = Path(directory) / 'summary.json'
                entry = (
                    'import sys; sys.path.insert(0,sys.argv[1]); '
                    'from scripts.cortensor_model_smoke import child; '
                    'sys.exit(child(sys.argv[2],local=sys.argv[3]=="local",report_path=sys.argv[4]))'
                )
                command = [sys.executable, '-I', '-c', entry, str(ROOT), str(config),
                           'local' if local else 'hosted', str(report)]
                run = subprocess.run(command, cwd=directory, env=env,
                    stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=630 if local else 90)
            except subprocess.TimeoutExpired:
                print(json.dumps({'verified': False, 'error': 'OpenMinion process deadline exceeded; no automatic retry',
                    'provider_requests': guard.calls}))
                return 1
        try:
            result = json.loads(report.read_bytes())
        except (OSError, ValueError):
            result = {'verified': False, 'error': 'SDK run did not return a verification summary'}
        result.update(model=model, llama_cpp_grammar=args.llama_cpp,
                      provider_requests=guard.calls, maximum_provider_requests=guard.MAX_REQUESTS,
                      provider_response_shapes=guard.response_shapes, response_model_checks=guard.response_models)
        if guard.timed_out:
            result.update(verified=False, error='Inference interrupted or timed out')
        elif not guard.calls or guard.response_models != ['matched'] * guard.calls or len(guard.response_shapes) != guard.calls:
            result.update(verified=False, error='Provider responses or model identity could not be verified')
        elif run.returncode != 0:
            result['verified'] = False
        print(json.dumps(result))
        return 0 if result.get('verified') is True else 1


if __name__ == '__main__':
    raise SystemExit(main())
