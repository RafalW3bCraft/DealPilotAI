#!/usr/bin/env python3
"""Explicit isolated operator foreground run; no dotenv, signing or daemon.

Export the separately prepared local profile and explicitly approved model
configuration. A retained, reviewed grant/deployment is required; this command
cannot create one, approve spending or bypass a wallet/provider prerequisite.
"""
import argparse
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys
from types import SimpleNamespace
from uuid import uuid4

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))


def _source():
    commit = subprocess.check_output(['git','rev-parse','HEAD'], cwd=ROOT, text=True).strip()
    dirty = subprocess.check_output(['git','status','--porcelain','--untracked-files=normal'], cwd=ROOT, text=True)
    files = ['commerce/reactive_foreground.py','commerce/reactive_foreground_store.py',
        'commerce/reactive_advice.py','commerce/reactive_operations.py','integrations/reactive/discovery.py',
        'integrations/reactive/verified_loop.py','integrations/reactive/runtime.py',
        'ai/agent.py','ai/providers.py','integrations/reactive/advisor.py','commerce/reactive_sample.py',
        'scripts/reactive_foreground.py','migrations/017_reactive_foreground.sql']
    return {'commit':commit,'clean':not bool(dirty),
        'sha256':{name:hashlib.sha256((ROOT/name).read_bytes()).hexdigest() for name in files}}


def _verify_actor(actor, project):
    import firebase_admin
    from firebase_admin import auth
    app=firebase_admin.initialize_app(options={'projectId':project},name='reactive-foreground-'+uuid4().hex)
    try:
        user=auth.get_user(actor,app=app)
        if user.uid!=actor or user.email_verified is not True or user.disabled is not False:
            raise PermissionError('Enabled verified operator required')
    finally:
        firebase_admin.delete_app(app)


def _model_config(environ):
    values={key:environ.get(key,'') for key in
        ('AI_PROVIDER','AI_MODEL','OPENAI_API_KEY','FEATHERLESS_API_KEY','AI_RESPONSE_FORMAT')}
    if (values['AI_PROVIDER'] not in {'openai','featherless'}
            or not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_./:-]{0,199}',values['AI_MODEL'])):
        raise ValueError('Explicit approved provider/model required')
    credential='OPENAI_API_KEY' if values['AI_PROVIDER']=='openai' else 'FEATHERLESS_API_KEY'
    if not values[credential].strip():
        raise ValueError('Approved provider credential required before any dispatch')
    values['AI_RESPONSE_FORMAT']=values['AI_RESPONSE_FORMAT'] or 'auto'
    if values['AI_RESPONSE_FORMAT'] not in {'auto','json_object','prompt'}:
        raise ValueError('Supported structured response format required')
    values.update(AI_MAX_RETRIES=0,AI_TIMEOUT_SECONDS=20)
    return SimpleNamespace(**values)


def _read_starts(path):
    from integrations.reactive.runtime import _object,_nonfinite
    from commerce.reactive_foreground import _starts
    with Path(path).open('rb') as stream:raw=stream.read(1025)
    if len(raw)>1024:raise ValueError('Bounded deployment starting blocks required')
    return _starts(json.loads(raw,object_pairs_hook=_object,parse_constant=_nonfinite))


def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('command',choices=('migrate','run'))
    parser.add_argument('--grant-id')
    parser.add_argument('--actor',required=True,help='Existing verified Firebase UID, never an email or secret')
    parser.add_argument('--organization',required=True)
    parser.add_argument('--start-blocks',help='Reviewed JSON object with exact origin/reactive/destination block integers')
    parser.add_argument('--authorize-inference',action='store_true')
    parser.add_argument('--output',required=True,help='New private JSON output; no overwrite')
    args=parser.parse_args(argv)
    if args.command=='run' and not (args.grant_id and args.start_blocks and args.authorize_inference):
        parser.error('run requires --grant-id, --start-blocks and --authorize-inference')
    directory=None
    try:
        source=_source()
        if args.command=='run' and not source['clean']:
            raise ValueError('Commit and review the entire candidate before approved inference')
        # Reserve output before account/database/network/model activity.
        fd=os.open(args.output,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
        with os.fdopen(fd,'w') as output:
            from commerce.reactive_sample import validate_sample_url,verify_sample_directory
            from commerce.merchant_directory import MerchantDirectory
            from commerce.reactive_operations import ReactiveOperations
            from commerce.reactive_foreground_store import ForegroundStore,migrate_foreground
            url=os.environ.get('COMMERCE_DATABASE_URL','')
            validate_sample_url(url)
            model_config=_model_config(os.environ) if args.command=='run' else None
            starts=_read_starts(args.start_blocks) if args.command=='run' else None
            project=os.environ.get('FIREBASE_PROJECT_ID','').strip()
            if not project:raise ValueError('Explicit Firebase project required')
            _verify_actor(args.actor,project)
            directory=MerchantDirectory(url,create_schema=False)
            profile=verify_sample_directory(directory)
            if profile['owner_uid']!=args.actor or profile['organization_id']!=args.organization:
                raise PermissionError('Sample owner and organization must match verified profile')
            if args.command=='migrate':
                migrate_foreground(directory.engine)
                result={'foreground_schema':1,'funds_moved':False,'model_called':False}
            else:
                from commerce.reactive_foreground import ForegroundWorker
                from commerce.reactive_advice import ReactiveAdvice
                operations=ReactiveOperations(directory,require_restricted_role=False)
                service=ReactiveAdvice.from_operating_grant(operations,args.grant_id,
                    actor=args.actor,organization_id=args.organization,config=model_config)
                result=ForegroundWorker(service,ForegroundStore(operations),start_blocks=starts).run(inference_authorized=True)
            json.dump({'recorded_utc':datetime.now(timezone.utc).isoformat(),'source':source,'command':args.command,
                       'environment':'isolated-loopback-sample','result':result},output,indent=2,allow_nan=False)
            output.write('\n')
        print('Foreground operation retained in the requested private output file.')
        return 0
    except Exception as exc:
        print(f'Foreground operation did not complete ({type(exc).__name__}); no automatic retry. Inspect configuration privately.',file=sys.stderr)
        return 1
    finally:
        if directory is not None:directory.close()


if __name__=='__main__':
    raise SystemExit(main())
