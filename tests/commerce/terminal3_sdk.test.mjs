// Actual pinned SDK encoding/transport, synthetic fetch only. No remote account.
import test from 'node:test';
import assert from 'node:assert/strict';
import { mkdtemp,writeFile,readFile,stat,rm } from 'node:fs/promises';
import { existsSync } from 'node:fs';
import { createHash } from 'node:crypto';
import { execFileSync } from 'node:child_process';
import { fileURLToPath } from 'node:url';
import os from 'node:os';
import path from 'node:path';
import { ReadOnlyT3Boundary, T3BoundaryError } from '../../integrations/terminal3/sdk_boundary.mjs';
import { main,sourceHistory } from '../../scripts/terminal3_inspect.mjs';
const root = fileURLToPath(new URL('../../', import.meta.url));

const did = character => `did:t3n:${character.repeat(40)}`;
const AGENT = did('a'), ORG = did('b'), SUBJECT = did('c');
const KEY = 't3n_key_synthetic.not-a-real-credential';
const policy = () => ({ expected_agent_did: AGENT, organization_did: ORG, subject_did: SUBJECT,
  contract_id: 'z:synthetic:procurement-policy', contract_version: '1.0.0',
  function_name: 'check', scopes: ['procurement.budget'], expires_at: 2000000100 });
const whoami = () => ({did: AGENT, organisations: [ORG], owner: did('d')});
const descriptor = () => ({ contract: policy().contract_id, version: '1.0.0', descriptor: {name:'check', mutates:false} });
const verdict = () => ({ authorised:true, disclosed:true, missing:[], satisfied:
  ['member_delegation','org_delegation'].map(grant => ({grant, contract:policy().contract_id,
    functions:['check'], scopes:['procurement.budget']})) });

function setup(changes={}) {
  const calls = [];
  const replies = {whoami:whoami(), 'describe.function':descriptor(), 'delegation.check':verdict(), ...changes};
  const fetchImpl = async (url, options) => {
    const request=JSON.parse(options.body);
    calls.push({url,options,request});
    return new Response(JSON.stringify(replies[request.method]), {status:200});
  };
  const client = new ReadOnlyT3Boundary({apiKey:KEY, policy:policy()}, {fetchImpl, now:()=>2000000000});
  return {client,calls,replies};
}

test('actual SDK resolves identity, versioned read-only descriptor and both delegation edges', async () => {
  const {client,calls}=setup();
  const result=await client.inspect();
  assert.equal(result.sdk_called,true);
  assert.equal(result.sdk_package,'@terminal3/t3n-client');
  assert.equal(result.observed_authorised,true);
  assert.equal(result.transport,'injected-fetch');
  assert.equal(result.payment_authorized,false);
  assert.equal(result.invocation_authorized,false);
  assert.equal(result.hardware_attestation_verified,false);
  assert.equal(calls.length,3);
  assert.deepEqual(calls.map(c=>c.request.method), ['whoami','describe.function','delegation.check']);
  assert.deepEqual(calls[2].request.params, {contract:policy().contract_id, pii_did:SUBJECT,
    functions:['check'],scopes:['procurement.budget']});
  assert.equal(calls[1].request.params.version,'1.0.0');
  for (const call of calls) {
    assert.equal(call.url,'https://cn-api.sg.testnet.t3n.terminal3.io/api/discover');
    assert.equal(call.options.redirect,'manual');
    assert.equal(call.options.headers['X-T3N-Api-Key'],KEY);
    assert.equal(call.options.method,'POST');
  }
  assert.equal(JSON.stringify(result).includes(KEY),false);
});

test('identity discovery can record the actual DID without deriving it or trusting owner link', async () => {
  const {client,calls}=setup();
  const result=await client.identity();
  assert.equal(result.did,AGENT);
  assert.equal(result.credential_organization_did,ORG);
  assert.equal('owner' in result,false);
  assert.equal(calls.length,1);
});

test('new-account identity needs no invented subject, contract or delegation',async()=>{
  let calls=0;
  const minimal={expected_agent_did:AGENT,organization_did:ORG,expires_at:2000000100};
  const client=new ReadOnlyT3Boundary({apiKey:KEY,policy:minimal}, {now:()=>2000000000,
    fetchImpl:async()=>{calls++;return new Response(JSON.stringify(whoami()));}});
  assert.equal((await client.identity()).did,AGENT);
  assert.equal(calls,1);
  Object.assign(minimal,policy()); // Caller mutation cannot add operation authority.
  await assert.rejects(client.inspect(),T3BoundaryError);
  assert.equal(calls,1); // No descriptor/delegation reads from incomplete policy.
});

test('identity-only policy cannot smuggle partial operation or unknown fields',()=>{
  const base={expected_agent_did:AGENT,organization_did:ORG,expires_at:2000000100};
  for(const patch of [{subject_did:SUBJECT},{scopes:['*']},{unexpected:'value'},
    {expected_agent_did:'made-up'},{expires_at:true}]) {
    assert.throws(()=>new ReadOnlyT3Boundary({apiKey:KEY,policy:{...base,...patch}}),T3BoundaryError);
  }
});

for (const change of ['wrong_agent','wrong_org','empty_orgs','malformed_did','owner_only']) {
  test(`identity ${change} fails before delegation inspection`, async () => {
    const identity=whoami();
    if(change==='wrong_agent') identity.did=did('e');
    if(change==='wrong_org') identity.organisations=[did('e')];
    if(change==='empty_orgs') identity.organisations=[];
    if(change==='malformed_did') identity.did='made-up-agent';
    if(change==='owner_only') {identity.organisations=[];identity.owner=ORG;}
    const {client,calls}=setup({whoami:identity});
    await assert.rejects(client.inspect(),T3BoundaryError);
    assert.equal(calls.length,1);
  });
}

for (const change of ['mutates','unknown_mutability','contract','version','function']) {
  test(`descriptor ${change} cannot authorize inspection`, async () => {
    const description=descriptor();
    if(change==='mutates') description.descriptor.mutates=true;
    if(change==='unknown_mutability') delete description.descriptor.mutates;
    if(change==='contract') description.contract='z:other:procurement-policy';
    if(change==='version') description.version='2.0.0';
    if(change==='function') description.descriptor.name='transfer';
    const {client,calls}=setup({'describe.function':description});
    await assert.rejects(client.inspect(),T3BoundaryError);
    assert.equal(calls.length,2);
  });
}

for (const change of ['denied','undisclosed','missing','missing_edge','wrong_scope','wrong_function',
  'wrong_contract','string_boolean','unknown_grant']) {
  test(`delegation ${change} fails closed`, async () => {
    const response=verdict();
    if(change==='denied') response.authorised=false;
    if(change==='undisclosed') response.disclosed=false;
    if(change==='missing') response.missing=[response.satisfied[0]];
    if(change==='missing_edge') response.satisfied.pop();
    if(change==='wrong_scope') response.satisfied[0].scopes=[];
    if(change==='wrong_function') response.satisfied[0].functions=['transfer'];
    if(change==='wrong_contract') response.satisfied[0].contract='z:other:procurement-policy';
    if(change==='string_boolean') response.authorised='true';
    if(change==='unknown_grant') response.satisfied[0].grant='legacy_grant';
    const {client}=setup({'delegation.check':response});
    await assert.rejects(client.inspect(),T3BoundaryError);
  });
}

for (const grant of ['member_delegation', 'org_delegation']) {
  test(`only the requested function and scopes may appear in the ${grant} observation`, async () => {
    for (const patch of [
      {functions:['check','forget']}, {functions:['check','check']},
      {scopes:['procurement.budget','profile.private']}, {scopes:['procurement.budget','procurement.budget']},
    ]) {
      const response=verdict();
      Object.assign(response.satisfied.find(edge=>edge.grant===grant),patch);
      const {client}=setup({'delegation.check':response});
      await assert.rejects(client.inspect(), /DELEGATION_DENIED/);
    }
  });
}

test('invalid host clock fails before making a discovery request', async () => {
  let calls=0;
  const client=new ReadOnlyT3Boundary({apiKey:KEY,policy:policy()}, {
    now:()=>-1,fetchImpl:async()=>{calls++;return new Response(JSON.stringify(whoami()));},
  });
  await assert.rejects(client.identity(), /POLICY_EXPIRED/);
  assert.equal(calls,0);
});

for(const status of [301,401,403,429,500]) {
  test(`HTTP ${status} never exposes echoed credential or retries`, async()=>{
    let calls=0;
    const client=new ReadOnlyT3Boundary({apiKey:KEY,policy:policy()}, {now:()=>2000000000,
      fetchImpl:async()=>{calls++;return new Response(KEY,{status});}});
    await assert.rejects(client.inspect(), error=>error instanceof T3BoundaryError && !String(error).includes(KEY));
    assert.equal(calls,1);
  });
}

test('bounded response and generic transport failure protect credentials', async()=>{
  for(const mode of ['oversized','invalid_json','network']) {
    const client=new ReadOnlyT3Boundary({apiKey:KEY,policy:policy()}, {now:()=>2000000000,
      fetchImpl:async()=>{
        if(mode==='network') throw Error(KEY);
        return new Response(mode==='oversized'?' '.repeat(65537):KEY);
      }});
    await assert.rejects(client.identity(),error=>error instanceof T3BoundaryError && !String(error).includes(KEY));
  }
});

test('expiry and mutable caller configuration cannot expand the read scope', async()=>{
  const current=policy();
  const responses={whoami:whoami(),'describe.function':descriptor(),'delegation.check':verdict()};
  const calls=[];
  const client=new ReadOnlyT3Boundary({apiKey:KEY,policy:current},{now:()=>2000000000,
    fetchImpl:async(url,options)=>{const body=JSON.parse(options.body);calls.push(body);
      return new Response(JSON.stringify(responses[body.method]));}});
  current.function_name='transfer';current.scopes.push('profile.private');
  assert.equal((await client.inspect()).observed_authorised,true);
  assert.deepEqual(calls[2].params.functions,['check']);
  assert.deepEqual(calls[2].params.scopes,['procurement.budget']);
  const expired=new ReadOnlyT3Boundary({apiKey:KEY,policy:policy()}, {now:()=>2000000100,
    fetchImpl:async()=>{throw Error('must not call');}});
  await assert.rejects(expired.identity(),T3BoundaryError);
});

test('financial functions, wrong endpoint, bad shape and missing credential are refused',()=>{
  for(const patch of [{function_name:'capture'}, {function_name:'wallet_transfer'},
    {contract_version:'*'}, {subject_did:'not-a-did'}, {scopes:['*']}, {expires_at:true},
    {baseUrl:'https://attacker.invalid'}, {unexpected:'value'}]) {
    assert.throws(()=>new ReadOnlyT3Boundary({apiKey:KEY,policy:{...policy(),...patch}}, {fetchImpl:async()=>{throw Error('must not request');}}),T3BoundaryError);
  }
  assert.throws(()=>new ReadOnlyT3Boundary({apiKey:'',policy:policy()}),T3BoundaryError);
  assert.throws(()=>new ReadOnlyT3Boundary({apiKey:'0x'+'a'.repeat(64),policy:policy()}),T3BoundaryError);
});

test('a source folder within another checkout cannot inherit the enclosing commit',()=>{
  assert.deepEqual(sourceHistory(path.join(root,'scripts')),{
    commit:null,tracked_changes:null,untracked_runtime_paths:null,
  });
});

test('operator CLI requires explicit remote flag, writes new private evidence and never stores credential',async()=>{
  const directory=await mkdtemp(path.join(os.tmpdir(),'dealpilot-t3-test-'));
  try {
    const file=path.join(directory,'policy.json'), output=path.join(directory,'observation.json');
    await writeFile(file,JSON.stringify(policy()),{mode:0o600});
    const {client,calls}=setup();
    const args=['inspect','--policy',file,'--output',output];
    assert.equal(await main(args,{T3N_AGENT_API_KEY:KEY},()=>client),1);
    assert.equal(calls.length,0);
    assert.equal(await main([...args,'--allow-remote'],{T3N_AGENT_API_KEY:KEY},()=>client),0);
    assert.equal((await stat(output)).mode&0o777,0o600);
    const raw=await readFile(output,'utf8'), record=JSON.parse(raw);
    assert.equal(record.result.transport,'injected-fetch');
    assert.equal(record.remote_contract_executed,false);
    assert.equal(record.funds_moved,false);
    if (existsSync(path.join(root,'.git'))) {
      assert.equal(record.source.commit,execFileSync('git',['rev-parse','HEAD'],{cwd:root,encoding:'utf8'}).trim());
      assert.equal(typeof record.source.tracked_changes,'boolean');
      assert.ok(Array.isArray(record.source.untracked_runtime_paths));
    } else {
      assert.equal(record.source.commit,null);
      assert.equal(record.source.tracked_changes,null);
      assert.equal(record.source.untracked_runtime_paths,null);
    }
    assert.equal(record.source.source_files.length,7);
    for (const file of record.source.source_files) {
      const actual=await readFile(path.join(root,file.path));
      assert.equal(file.sha256,createHash('sha256').update(actual).digest('hex'));
    }
    assert.equal(raw.includes(KEY),false);
    assert.equal(await main([...args,'--allow-remote'],{T3N_AGENT_API_KEY:KEY},()=>client),1);
    assert.equal(calls.length,3);
  } finally {await rm(directory,{recursive:true,force:true});}
});

test('SDK abort ends ignored-signal fetch and body reads without waiting for cancellation',async(t)=>{
  const timer=globalThis.setTimeout;
  t.mock.method(globalThis,'setTimeout',(fn,ms,...args)=>timer(fn,ms===5000?5:ms,...args));
  for(const mode of ['fetch','body']) {
    const client=new ReadOnlyT3Boundary({apiKey:KEY,policy:policy()},{now:()=>2000000000,
      fetchImpl:async()=>mode==='fetch'?new Promise(()=>{}):new Response(new ReadableStream({
        pull(){return new Promise(()=>{});},cancel(){return new Promise(()=>{});},
      }))});
    await assert.rejects(client.identity(),T3BoundaryError);
  }
});

test('CLI verifies a newly provisioned identity using only actual agent and org DIDs',async()=>{
  const directory=await mkdtemp(path.join(os.tmpdir(),'dealpilot-t3-identity-'));
  try {
    const file=path.join(directory,'identity.json'), output=path.join(directory,'evidence.json');
    await writeFile(file,JSON.stringify({expected_agent_did:AGENT,organization_did:ORG,
      expires_at:2000000100}),{mode:0o600});
    let calls=0;
    const factory=config=>new ReadOnlyT3Boundary(config,{now:()=>2000000000,
      fetchImpl:async()=>{calls++;return new Response(JSON.stringify(whoami()));}});
    assert.equal(await main(['identity','--policy',file,'--output',output,'--allow-remote'],
      {T3N_AGENT_API_KEY:KEY},factory),0);
    const record=JSON.parse(await readFile(output,'utf8'));
    assert.equal(calls,1);
    assert.equal(record.result.did,AGENT);
    assert.equal(record.result.invocation_authorized,false);
    assert.equal('subject_did' in record.result,false);
    assert.equal(record.result.contract_ownership_verified,false);
  } finally {await rm(directory,{recursive:true,force:true});}
});

// The vault reads its own private KV map and needs no profile scope grants.
test('no external profile scopes is valid for a KV-only contract',async()=>{
 const p={...policy(),scopes:[]};const replies={whoami:whoami(),'describe.function':descriptor(),'delegation.check':{...verdict(),satisfied:verdict().satisfied.map(v=>({...v,scopes:[]}))}};
 const client=new ReadOnlyT3Boundary({apiKey:KEY,policy:p},{now:()=>2000000000,fetchImpl:async(_url,opts)=>new Response(JSON.stringify(replies[JSON.parse(opts.body).method]))});
 assert.deepEqual((await client.inspect()).scopes,[]);
});

// Owner-session policy review. Use the SDK's real wire helpers with synthetic rows.
import {reviewMemberDelegation} from '../../integrations/terminal3/member_delegation.mjs';
import {fanOutGrant, parseMemberDelegationDoc, readOnlyScopes}
  from '../../integrations/terminal3/node_modules/@terminal3/t3n-sdk/dist/index.esm.js';
const START = 2000000000;
const expectedCheck = () => ({
  agent_did: AGENT, contract_id: 'z:'+'d'.repeat(40)+':procurement-vault', contract_version: '1.0.0',
  valid_from_secs: START, valid_until_secs: START+600,
});
function ownerDocument() {
  const expected = expectedCheck();
  const grants = fanOutGrant({
    grantee: expected.agent_did, contract_id: expected.contract_id,
    version_req: '='+expected.contract_version, scopes: [], allowed_hosts: [],
    window: {valid_from_secs: START+10, valid_until_secs: START+500},
  }, ['check']);
  return parseMemberDelegationDoc({grants, discover_dids: []});
}
const denied = (doc, policy=expectedCheck(), now=START+10) =>
  assert.throws(() => reviewMemberDelegation(doc, policy, now),
    error => error.message === 'Terminal 3 member delegation unavailable');

test('member grant review observes only the pinned check during its narrow window', () => {
  const doc = ownerDocument();
  doc.grants.push({...doc.grants[0], grantee: did('e'), function: 'store'});
  const before = JSON.stringify(doc);
  for (const now of [START+10, START+499]) {
    const result = reviewMemberDelegation(doc, expectedCheck(), now);
    assert.deepEqual(result, {member_grant_observed: true, expires_at: START+500,
      invocation_authorized: false, payment_authorized: false});
    assert.ok(Object.isFrozen(result));
  }
  assert.equal(JSON.stringify(doc), before);
  for (const now of [START+9, START+500, START+600, NaN, START+10.1, String(START+10)]) {
    denied(doc, expectedCheck(), now);
  }
});

test('member review refuses missing, sparse, excessive, malformed or broad policy documents', () => {
  const doc = ownerDocument();
  for (const document of [null, parseMemberDelegationDoc(null), verdict(), {}, {...doc, grants: {}},
    {...doc, discover_dids: [SUBJECT]}, {...doc, discover_dids: null}, {...doc, unknown: true},
    {...doc, grants: [null, ...doc.grants]}, {...doc, grants: [, ...doc.grants]},
    {...doc, grants: new Array(10000)}, {...doc, grants: [Object.create(doc.grants[0])]}]) {
    denied(document);
  }
  for (const field of Object.keys(doc.grants[0])) {
    const missing = ownerDocument();
    delete missing.grants[0][field];
    denied(missing);
  }
});

test('broader or ambiguous member grants are never evidence for this operation', () => {
  for (const patch of [
    {grantee: did('d')}, {grantee: [AGENT]}, {grantee: '*'}, {contract_id: '*'},
    {contract_id: policy().contract_id}, {function: 'forget'}, {function: '*'},
    {version_req: '1.0.0'}, {version_req: '=1.0.1'}, {version_req: '^1.0.0'}, {version_req: '*'},
    {scopes: readOnlyScopes(['profile'])}, {scopes: null}, {legacy_read_scopes: []},
    {allowed_hosts: ['https://unapproved.invalid']}, {allowed_hosts: null}, {extra: KEY},
    {window: {}}, {window: null}, {window: {valid_until_secs: START+30}},
    {window: {valid_from_secs: START, valid_until_secs: START+601}},
    {window: {valid_from_secs: START-1, valid_until_secs: START+10}},
    {window: {valid_from_secs: START, valid_until_secs: String(START+30)}},
    {window: {valid_from_secs: START, valid_until_secs: START+30, extra: true}},
  ]) {
    const doc = ownerDocument();
    Object.assign(doc.grants[0], patch);
    denied(doc);
  }
});

test('a second grant for this agent, including aliases and wildcards, blocks review', () => {
  for (const patch of [{}, {function: 'store'}, {grantee: '*'}, {grantee: did('A')},
    {contract_id: '*'}, {contract_id: policy().contract_id}, {function: '*'}]) {
    const doc = ownerDocument();
    doc.grants.unshift({...doc.grants[0], ...patch});
    denied(doc);
  }
});

test('expected grant bounds and contract pins must themselves be narrow and canonical', () => {
  for (const patch of [{agent_did: [AGENT]}, {agent_did: did('A')}, {agent_did: '*'},
    {contract_id: '*'}, {contract_version: '01.0.0'}, {contract_version: '*'},
    {valid_from_secs: false}, {valid_until_secs: START+3601}, {valid_until_secs: START},
    {valid_until_secs: Infinity}, {scopes: ['other']}]) {
    const doc = ownerDocument(), expected = {...expectedCheck(), ...patch};
    Object.assign(doc.grants[0], {grantee: expected.agent_did, contract_id: expected.contract_id,
      version_req: '='+expected.contract_version});
    denied(doc, expected);
  }
  denied(ownerDocument(), null);
});
