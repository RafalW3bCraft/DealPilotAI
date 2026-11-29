"""Operator CLI for the authorized local Development experiment. Never public.

All administration goes through official CLIv2; secrets and raw responses remain
under ignored flagsmith/private/. Stages do not silently retry failed operations.
"""
import argparse
import datetime
import importlib.util
import json
import os
from pathlib import Path
import shlex
import subprocess

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('flagsmith_local_bootstrap', ROOT / 'flagsmith/bootstrap.py')
bootstrap = importlib.util.module_from_spec(spec)
spec.loader.exec_module(bootstrap)
PRIVATE = ROOT / 'flagsmith/private'
STATE = PRIVATE / 'experiment.json'


class Admin:
    def __init__(self):
        handoff = bootstrap.read_private(bootstrap.HANDOFF)
        envs = [e for e in handoff['environments'] if e['name'] == 'Development']
        if len(envs) != 1:
            raise ValueError('Exactly one local Development environment is required')
        self.project = handoff['project_id']
        self.environment = envs[0]['api_key']
        self.env = {k: v for k, v in os.environ.items() if not k.startswith('FLAGSMITH_')}
        source = ROOT / 'flagsmith/flagsmith.env'
        if source.is_symlink() or source.stat().st_mode & 0o777 != 0o600:
            raise ValueError('Private CLI export must be mode0600')
        for line in source.read_text().splitlines():
            fields = shlex.split(line)
            if len(fields) != 2 or fields[0] != 'export':
                raise ValueError('Unexpected CLI export format')
            key, value = fields[1].split('=', 1)
            if key not in {'FLAGSMITH_API_URL', 'FLAGSMITH_API_KEY_localhost_8000'}:
                raise ValueError('Unexpected CLI export name')
            self.env[key] = value
        if self.env.get('FLAGSMITH_API_URL') != 'http://localhost:8000':
            raise ValueError('Administration is restricted to this local instance')
        self.env.update(FLAGSMITH_PROJECT=str(self.project), FLAGSMITH_ENVIRONMENT=self.environment,
            FLAGSMITH_NO_INPUT='true', FLAGSMITH_CONFIG_PATH=str(PRIVATE / 'flagsmith.json'),
            NO_PROXY='localhost,127.0.0.1,::1', no_proxy='localhost,127.0.0.1,::1')
        self.path = 'api/v1/environments/' + self.environment + '/'

    def run(self, *args, body=None, working_directory=ROOT, use_binding=True, allow_empty=False):
        command = [str(Path.home() / '.local/bin/flagsmith'), *args, '--json']
        if body is not None:
            command += ['--input', '-']
        environment = dict(self.env)
        if not use_binding:
            environment.pop('FLAGSMITH_CONFIG_PATH', None)
        result = subprocess.run(command, input=None if body is None else json.dumps(body),
            env=environment, capture_output=True, text=True, timeout=30, cwd=working_directory)
        bootstrap.write_private(PRIVATE / 'experiment-last-command.json', {
            'command': bootstrap.redact(' '.join(command)), 'exit_code': result.returncode,
            'stdout': result.stdout, 'stderr': result.stderr})
        if result.returncode:
            raise RuntimeError(bootstrap.redact(result.stderr).strip())
        return None if allow_empty and not result.stdout.strip() else json.loads(result.stdout)

    def api(self, method, suffix, body=None):
        return self.run('api', self.path + suffix, '-X', method, body=body)

    def initialize(self):
        config = PRIVATE / 'flagsmith.json'
        if config.exists():
            raise ValueError('Repository binding already exists; preserved')
        # CLIv2 init always writes flagsmith.json in cwd, not --config-path.
        # An explicitly supplied input config must already exist. For first
        # binding, omit that input override and run in the private directory.
        result = self.run('init', working_directory=PRIVATE, use_binding=False, allow_empty=True)
        config.chmod(0o600)
        saved = bootstrap.read_private(config)
        if (saved.get('project') != self.project or saved.get('environment') != self.environment
                or saved.get('apiUrl') != 'http://localhost:8000'):
            raise ValueError('CLI binding does not match the authorized local environment')
        print('Repository CLI binding created for local Development')
        features = self.run('feature', 'list')
        bootstrap.write_private(PRIVATE / 'initial-features.json', features)
        print('Feature list response type:', type(features).__name__)
        return result

    def configure(self):
        if STATE.exists():
            raise ValueError('Experiment state already exists; inspect before creating resources')
        name = 'dealpilot_recommendation_experience'
        features = self.run('feature', 'list')
        matching = [f for f in features if f.get('name') == name]
        if len(matching) > 1:
            raise ValueError('Ambiguous existing feature; preserved')
        feature = (self.run('feature', 'get', name) if matching else
            self.run('feature', 'create', name, '--value', 'control', '--enabled'))
        bootstrap.write_private(PRIVATE / 'created-feature.json', feature)
        print('Feature verified; response fields:', ','.join(feature) if isinstance(feature, dict) else type(feature).__name__)
        details = self.run('feature', 'get', name)
        variants = details.get('variants', [])
        if not variants:
            # This mutating command reports success on stderr, even with --json.
            self.run('feature', 'variant', 'add', name, '--value', 'transparent_budget',
                     '--key', 'transparent_budget', '--weight', '0', allow_empty=True)
            details = self.run('feature', 'get', name)
            variants = details.get('variants', [])
        if (details.get('default_value') != 'control' or details.get('enabled') is not True
                or len(variants) != 1 or variants[0].get('key') != 'transparent_budget'
                or variants[0].get('value') != 'transparent_budget' or variants[0].get('weight') != 0):
            raise ValueError('Existing flag differs from reviewed control/treatment plan; preserved')
        bootstrap.write_private(PRIVATE / 'feature-details.json', details)
        print('Feature details saved privately for schema verification before metric/experiment creation')

    def prepare(self):
        if STATE.exists():
            raise ValueError('Experiment state already exists; preserved without duplicate creation')
        feature = bootstrap.read_private(PRIVATE / 'feature-details.json')
        metrics = bootstrap.rows(self.api('GET', 'experiment-metrics/'))
        if metrics:
            raise ValueError('Metrics already exist; inspect before adding resources')
        metric = self.api('POST', 'experiment-metrics/', body={
            'name': 'Successful recommendation-to-quote progression', 'aggregation': 'occurrence',
            'direction': 'up', 'definition': {'version': 1, 'event': 'cart_quote_created'}})
        bootstrap.write_private(PRIVATE / 'created-metric.json', metric)
        if type(metric.get('id')) is not int:
            raise ValueError('Metric response lacks authoritative identifier')
        experiment = self.api('POST', 'experiments/', body={
            'feature': feature['id'], 'name': 'Recommendation budget transparency',
            'hypothesis': 'Showing catalog-grounded budget and remaining-budget information increases recommendation-to-quote progression.',
            'metrics': [{'metric': metric['id'], 'expected_direction': 'increase'}],
            'experiment_rollout': {'enabled': True, 'rollout_percentage': 100,
                'feature_state_value': {'type': 'string', 'value': 'control'},
                'multivariate_feature_state_values': [{'multivariate_feature_option': feature['variants'][0]['id'],
                                                     'percentage_allocation': 50}]}})
        bootstrap.write_private(PRIVATE / 'created-experiment.json', experiment)
        if type(experiment.get('id')) is not int:
            raise ValueError('Experiment response lacks authoritative identifier')
        bootstrap.write_private(STATE, {'experiment_id': experiment['id'], 'metric_id': metric['id'],
            'feature_id': feature['id'], 'variation_id': feature['variants'][0]['id']})
        print('Metric and experiment created; experiment not started. IDs:', metric['id'], experiment['id'])

    def start(self):
        state = bootstrap.read_private(STATE)
        result = self.api('POST', f"experiments/{state['experiment_id']}/start/", body={})
        bootstrap.write_private(PRIVATE / 'started-experiment.json', result)
        current = self.api('GET', f"experiments/{state['experiment_id']}/")
        bootstrap.write_private(PRIVATE / 'running-experiment.json', current)
        if current.get('status') != 'running':
            raise ValueError('Experiment is not authoritatively running')
        print('Experiment running, ID', state['experiment_id'])

    def refresh_results(self):
        state = bootstrap.read_private(STATE)
        now = datetime.datetime.now(datetime.UTC)
        previous = state.get('results_refresh_requested_at')
        if previous and (now - datetime.datetime.fromisoformat(previous)).total_seconds() < 300:
            raise ValueError('Result refresh is limited to once per five minutes; use read-results')
        # Persist before the request, so an uncertain response cannot cause a retry.
        state['results_refresh_requested_at'] = now.isoformat()
        bootstrap.write_private(STATE, state)
        result = self.run('api', self.path + f"experiments/{state['experiment_id']}/results/refresh/",
                          '-X', 'POST', body={}, allow_empty=True)
        bootstrap.write_private(PRIVATE / 'results-refresh-response.json', result)
        print('Result refresh requested once; read results without requesting another refresh')

    def read_results(self):
        state = bootstrap.read_private(STATE)
        result = self.api('GET', f"experiments/{state['experiment_id']}/results/")
        bootstrap.write_private(PRIVATE / 'experiment-results.json', result)
        results = result.get('results')
        if not isinstance(results, dict):
            raise ValueError('Result response lacks the documented results envelope')
        print('Results retrieved; payload available:', results.get('payload') is not None,
              'provider error present:', results.get('last_error_at') is not None)


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('stage', choices=['init', 'configure', 'prepare', 'start', 'refresh-results', 'read-results'])
    args = parser.parse_args()
    try:
        admin = Admin()
        {'init': admin.initialize, 'configure': admin.configure,
         'prepare': admin.prepare, 'start': admin.start,
         'refresh-results': admin.refresh_results, 'read-results': admin.read_results}[args.stage]()
    except Exception as error:
        print(type(error).__name__ + ': ' + bootstrap.redact(str(error)))
        raise SystemExit(1) from None
