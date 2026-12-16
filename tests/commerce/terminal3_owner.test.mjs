// Actual SDK input builder with isolated session, identity and consent doubles.
import test from 'node:test';
import assert from 'node:assert/strict';
import {inspectOwnerSession} from '../../integrations/terminal3/owner_session.mjs';

const did = c => 'did:t3n:'+c.repeat(40);
const pin = {agent_did:did('a'), contract_id:'z:'+'b'.repeat(40)+':procurement-vault',
  contract_version:'1.0.0', valid_from_secs:100, valid_until_secs:700};
const scope = {subject:did('c'), provider:'google', minimumManifestVersion:10, binding:'f'.repeat(64), grant:pin};
function fixture(change='') {
  let time=201, current=scope.binding;
  const seen=[];
  let sessionId='synthetic-session';
  const client = {
    getSessionId:()=>({value:sessionId}),
    async handshake() {seen.push('handshake'); if(change==='transport') throw Error('private detail');
      return {authenticated:change==='preauthenticated', sessionId:{value:sessionId},
        did:change==='prior subject'?{value:scope.subject}:undefined};},
    async authenticate({method, credentials}) {
      seen.push('authenticate');
      assert.equal(method, 'oidc');
      assert.equal(credentials.provider,'google');
      if(change==='skipped') return {value:scope.subject};
      if(change==='signout') current=null;
      assert.equal(await credentials.getIdToken('n'.repeat(32)), 'synthetic-token');
      if(change==='repeat') await credentials.getIdToken('m'.repeat(32));
      return {value:change==='wrong subject'?did('d'):scope.subject};
    },
    getDid:()=>({value:scope.subject}), isAuthenticated:()=>true,
    async getMemberDelegation() {
      seen.push('read');
      if(change==='different session') sessionId='other';
      if(change==='rotation') current='e'.repeat(64);
      if(change==='expiry') time=720;
      return {discover_dids:[], grants:[{grantee:pin.agent_did,contract_id:pin.contract_id,
        version_req:'=1.0.0', function:change==='broad'?'*':'check', scopes:[],allowed_hosts:[],
        window:{valid_from_secs:200,valid_until_secs:600}}]};
    },
  };
  const bridge = {
    async currentBinding(){return current;},
    async exchange({nonce,state,provider,signal}){
      assert.equal(nonce,'n'.repeat(32));
      assert.equal(provider,scope.provider);
      assert.equal(signal.aborted,false);
      assert.match(state,/^[0-9a-f]{64}$/);
      seen.push('exchange');
      if(change==='logout during redirect') current=null;
      return {state:change==='state'?'wrong':state, nonce:change==='nonce'?'wrong':nonce,
        binding:change==='account'?'a'.repeat(64):scope.binding, idToken:'synthetic-token'};
    },
  };
  return {seen, bridge, run:(options=scope)=>inspectOwnerSession(options, bridge,
    {open:async()=>client, now:()=>time})};
}
test('one nonce-bound login and member check produce only a local observation',async()=>{
  const {seen,run}=fixture();
  const result=await run();
  assert.deepEqual(seen,['handshake','authenticate','exchange','read']);
  assert.deepEqual(result,{source:'controlled-session',member_grant_observed:true,expires_at:600,
    invocation_authorized:false,payment_authorized:false});
});
for(const change of ['transport','preauthenticated','prior subject','different session','skipped','wrong subject','signout','repeat',
  'state','nonce','account','logout during redirect','rotation','expiry','broad']) {
  test('owner session refuses '+change,async()=>{
    const {run,seen}=fixture(change);
    await assert.rejects(run(),{message:'Terminal 3 owner session unavailable'});
    if(!['rotation','expiry','broad','different session'].includes(change)) assert.ok(!seen.includes('read'));
    if(['transport','signout','preauthenticated'].includes(change)) assert.ok(!seen.includes('exchange'));
  });
}
test('untrusted context cannot start owner login',async()=>{
  for(const patch of [{provider:''},{subject:pin.agent_did},{binding:'bad'},{minimumManifestVersion:0},
    {grant:{...pin,valid_until_secs:150}}, {subject:'untrusted'}, {binding:'1'.repeat(64)}]){
    const {run,seen}=fixture();
    await assert.rejects(run({...scope,...patch}),{message:'Terminal 3 owner session unavailable'});
    assert.deepEqual(seen,[]);
  }
});

test('a stalled identity redirect is aborted at expiry and cannot continue later',async()=>{
  const {seen, bridge, run}=fixture();
  let signal, release;
  bridge.exchange = options => new Promise(resolve=>{
    signal=options.signal;
    release=()=>resolve({...options,binding:scope.binding,idToken:'synthetic-token'});
  });
  const options={...scope,grant:{...pin,valid_until_secs:202}};
  await assert.rejects(run(options),{message:'Terminal 3 owner session unavailable'});
  assert.equal(signal.aborted,true);
  release();
  await new Promise(resolve=>setImmediate(resolve));
  assert.deepEqual(seen,['handshake','authenticate']);
});

import {preflight} from '../../integrations/terminal3/preflight.mjs';
test('credential-free SDK preflight needs permission, a manifest floor and the fixed HTTPS route', async()=>{
  let calls=0;
  const options={manifest:async floor=>({source:{manifest_version:floor},rtmr1_allowlist:['measurement']}),
    transport:()=>async (endpoint,options)=>{
      calls++;
      assert.equal(endpoint,'https://cn-api.sg.testnet.t3n.terminal3.io/status');
      assert.equal(options.method,'GET');
      assert.equal(options.redirect,'manual');
      assert.equal(options.headers,undefined);
      return new Response('sensitive');
    }};
  const args=['--allow-public-read','1795750395'];
  for (const invalid of [[],['--other',args[1]],[args[0],'123'],[...args,'https://example.invalid']]) {
    assert.equal((await preflight(invalid,options)).stage,'invalid_floor_or_permission');
  }
  assert.equal((await preflight(args,{...options,manifest:async()=>({})})).stage,'manifest_rejected');
  assert.equal(calls,0);
  const ok=await preflight(args,options);
  assert.equal(calls,1);
  assert.equal(ok.stage,'status_read');
  assert.equal(ok.tls_key_attestation_verified,false);
  for(const bad of [{manifest:async()=>{throw Error('sensitive');}},
    {transport:()=>async()=>{throw Error('sensitive');}}, {transport:()=>async()=>new Response('sensitive',{status:400})}]){
    const result=await preflight(args,{...options,...bad});
    assert.equal(result.tls_key_attestation_verified,false);
    assert.ok(!JSON.stringify(result).includes('sensitive'));
  }
});
