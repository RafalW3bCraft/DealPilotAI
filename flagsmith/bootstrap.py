#!/usr/bin/env python3
"""Operator-only bootstrap for the isolated local evaluation instance.

No redirects, proxies, automatic request retries, credential output or public
experiment activation. Run one verified stage at a time after startup.
"""
import argparse
import datetime
import json
import os
from pathlib import Path
import secrets
import shlex
import stat
import tempfile
from urllib.error import HTTPError
from urllib.parse import quote
from urllib.request import HTTPRedirectHandler, ProxyHandler, Request, build_opener

ROOT = Path(__file__).resolve().parent
PRIVATE = ROOT / 'private'
ADMIN = PRIVATE / 'admin-credentials.json'
HANDOFF = PRIVATE / 'handoff.json'
CLI = PRIVATE / 'cli-credentials.json'
BASE = 'http://127.0.0.1:8000'


class NoRedirects(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def read_private(path):
    if path.is_symlink() or stat.S_IMODE(path.stat().st_mode) != 0o600:
        raise ValueError('Private file must be a regular mode0600 file')
    return json.loads(path.read_text())


def write_private(path, value):
    if path.parent != PRIVATE or path.is_symlink():
        raise ValueError('Invalid private output path')
    with tempfile.NamedTemporaryFile(mode='w', dir=PRIVATE, delete=False) as file:
        os.fchmod(file.fileno(), 0o600)
        json.dump(value, file, indent=2)
        file.write('\n')
        file.flush()
        os.fsync(file.fileno())
        name = file.name
    os.replace(name, path)


def redact(text):
    values = []
    for path in (ADMIN, HANDOFF, CLI):
        if not path.exists():
            continue
        def collect(value):
            if isinstance(value, str) and len(value) >= 12:
                values.append(value)
            elif isinstance(value, dict):
                for child in value.values():
                    collect(child)
            elif isinstance(value, list):
                for child in value:
                    collect(child)
        collect(read_private(path))
    for line in (ROOT / '.env').read_text().splitlines():
        if not line.strip() or line.lstrip().startswith('#') or '=' not in line:
            continue
        key, value = line.split('=', 1)
        if value and ('SECRET' in key or 'PASSWORD' in key):
            values.append(value)
    for value in sorted(values, key=len, reverse=True):
        text = text.replace(value, '[REDACTED]')
    return text


def api(method, path, body=None, token=None):
    if not path.startswith(('/api/v1/', '/version/')) or '..' in path:
        raise ValueError('Only fixed local API paths are supported')
    headers = {'Accept': 'application/json'}
    if body is not None:
        headers['Content-Type'] = 'application/json'
    if token:
        headers['Authorization'] = 'Token ' + token
    request = Request(BASE + path, method=method, headers=headers,
                      data=None if body is None else json.dumps(body).encode())
    try:
        with build_opener(ProxyHandler({}), NoRedirects()).open(request, timeout=15) as response:
            data = response.read(2_097_153)
            if len(data) > 2_097_152:
                raise ValueError('Local API response exceeded bound')
            return json.loads(data)
    except HTTPError as error:
        error.close()
        raise RuntimeError(f'{method} {redact(path)} returned HTTP {error.code}; response body withheld to protect credentials') from None


def evidence(stage, **result):
    path = ROOT / 'setup-evidence.json'
    data = json.loads(path.read_text())
    data.setdefault('verified_stages', []).append(dict(stage=stage,
        observed_at_utc=datetime.datetime.now(datetime.UTC).isoformat(), **result))
    data['status'] = 'CONFIGURING'
    path.write_text(json.dumps(data, indent=2) + '\n')
    print(stage + ': verified')


def rows(value):
    if isinstance(value, list):
        return value
    if isinstance(value, dict) and isinstance(value.get('results'), list) and not value.get('next'):
        return value['results']
    raise ValueError('Unexpected or paginated resource list; stop for inspection')


def choose_or_create(path, name, fields, token):
    matches = [r for r in rows(api('GET', path, token=token)) if r.get('name') == name]
    if len(matches) > 1:
        raise ValueError('Ambiguous existing resource names; stop for inspection')
    result = matches[0] if matches else api('POST', path, dict(name=name, **fields), token)
    if result.get('name') != name or type(result.get('id')) is not int:
        raise ValueError('Resource response does not match requested identity')
    return result


def admin():
    version = api('GET', '/version/')
    details = version.get('self_hosted_data')
    if not isinstance(details, dict) or type(details.get('has_users')) is not bool:
        raise ValueError('Version response lacks authoritative bootstrap state')
    if details['has_users']:
        if not ADMIN.exists() or not read_private(ADMIN).get('key'):
            raise ValueError('Users already exist; existing-account authentication required')
        verify_admin(read_private(ADMIN))
        return evidence('admin', reused_previous_bootstrap=True)
    credentials = read_private(ADMIN) if ADMIN.exists() else dict(
        email='admin@example.com', password=secrets.token_urlsafe(32), first_name='Admin', last_name='User')
    write_private(ADMIN, credentials)  # Preserve recovery material before the write.
    result = api('POST', '/api/v1/auth/users/', dict(credentials,
        re_password=credentials['password'], superuser=True))
    if not isinstance(result.get('key'), str) or not result['key']:
        raise ValueError('Bootstrap response has no token; stop before further writes')
    credentials['key'] = result['key']
    write_private(ADMIN, credentials)
    verify_admin(credentials)
    evidence('admin', created=True, email=credentials['email'])


def verify_admin(credentials):
    profile = api('GET', '/api/v1/auth/users/me/', token=credentials['key'])
    if profile.get('email') != 'admin@example.com' or profile.get('is_superuser') is not True:
        raise ValueError('Bootstrap token does not identify the expected administrator')


def resources():
    token = read_private(ADMIN)['key']
    org = choose_or_create('/api/v1/organisations/', 'DealPilotAI', {}, token)
    evidence('organization', id=org['id'], name=org['name'])
    project = choose_or_create('/api/v1/projects/', 'DealPilotAI Toggle Wars',
        {'organisation': org['id']}, token)
    if project.get('organisation') != org['id']:
        raise ValueError('Project organization mismatch')
    evidence('project', id=project['id'], name=project['name'])
    environment_list = rows(api('GET', '/api/v1/environments/?project=' + str(project['id']), token=token))
    environments = []
    for name in ['Development', 'Production']:
        matches = [r for r in environment_list if r.get('name') == name and r.get('project') == project['id']]
        if len(matches) > 1:
            raise ValueError('Ambiguous environments; stop for inspection')
        env = matches[0] if matches else api('POST', '/api/v1/environments/',
            {'name': name, 'project': project['id']}, token)
        if env.get('project') != project['id'] or env.get('name') != name or not isinstance(env.get('api_key'), str):
            raise ValueError('Environment binding mismatch')
        environments.append({k: env[k] for k in ['id', 'name', 'api_key', 'project']})
        evidence('environment', id=env['id'], name=name)
    write_private(HANDOFF, dict(organization_id=org['id'], project_id=project['id'],
        environments=environments, dashboard_url='http://localhost:8000',
        sdk_api_url='http://localhost:8000/api/v1/', sdk_events_url='http://localhost:8000/api/'))


def warehouses():
    token = read_private(ADMIN)['key']
    version = api('GET', '/version/')
    enabled = version.get('experimentation_enabled', version.get('self_hosted_data', {}).get('experimentation_enabled'))
    if enabled is not True:
        return evidence('warehouses', skipped=True, reason='experimentation_enabled is not true')
    handoff = read_private(HANDOFF)
    for env in handoff['environments']:
        path = '/api/v1/environments/' + quote(env['api_key'], safe='') + '/warehouse-connections/'
        existing = rows(api('GET', path, token=token))
        if len(existing) > 1:
            raise ValueError('Unexpected multiple warehouse connections')
        if not existing:
            api('POST', path, {'warehouse_type': 'postgres', 'config': {'source': 'flagsmith_database'}}, token)
        result = rows(api('GET', path, token=token))
        if (len(result) != 1 or result[0].get('status') != 'connected'
                or result[0].get('warehouse_type') != 'postgres'
                or result[0].get('config') != {'source': 'flagsmith_database'}):
            raise ValueError('Warehouse is not the connected built-in PostgreSQL source; stop before further writes')
        evidence('warehouse', environment=env['name'], status='connected')


def cli_key():
    target = ROOT / 'flagsmith.env'
    if target.exists() or target.is_symlink():
        raise ValueError('CLI environment file already exists; preserved without overwrite')
    credentials = read_private(ADMIN)
    verify_admin(credentials)
    handoff = read_private(HANDOFF)
    path = '/api/v1/organisations/' + str(handoff['organization_id']) + '/master-api-keys/'
    existing = [r for r in rows(api('GET', path, token=credentials['key']))
                if r.get('name') == 'Flagsmith CLI']
    if CLI.exists():
        raise ValueError('CLI credentials already saved; verify them without creating another key')
    if existing:
        raise ValueError('A named CLI key already exists without private recovery material; stop for inspection')
    result = api('POST', path, {'name': 'Flagsmith CLI', 'is_admin': True}, credentials['key'])
    if not isinstance(result.get('key'), str) or not result['key']:
        raise ValueError('Master-key response has no secret; stop before further writes')
    write_private(CLI, {'key': result['key'], 'organization_id': handoff['organization_id']})
    export_cli()


def export_cli():
    """Recover an already saved key without issuing any remote write."""
    target = ROOT / 'flagsmith.env'
    if target.exists() or target.is_symlink():
        raise ValueError('CLI environment file already exists; preserved without overwrite')
    saved = read_private(CLI)
    handoff = read_private(HANDOFF)
    if saved.get('organization_id') != handoff['organization_id']:
        raise ValueError('Saved CLI key organization does not match local handoff')
    if not isinstance(saved.get('key'), str) or not saved['key']:
        raise ValueError('Saved CLI key is missing')
    content = ('export FLAGSMITH_API_URL=http://localhost:8000\n'
               'export FLAGSMITH_API_KEY_localhost_8000=' + shlex.quote(saved['key']) + '\n')
    with open(target, 'x', opener=lambda name, flags: os.open(name, flags, 0o600)) as file:
        file.write(content)
        file.flush()
        os.fsync(file.fileno())
    evidence('cli_key_export', name='Flagsmith CLI', organization_id=handoff['organization_id'])


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('stage', choices=['admin', 'resources', 'warehouses', 'cli-key', 'cli-export'])
    args = parser.parse_args()
    try:
        {'admin': admin, 'resources': resources, 'warehouses': warehouses,
         'cli-key': cli_key, 'cli-export': export_cli}[args.stage]()
    except Exception as error:
        print(type(error).__name__ + ': ' + redact(str(error)))
        raise SystemExit(1) from None
