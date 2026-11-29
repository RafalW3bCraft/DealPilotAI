// Real SDK dependency; injected verifier/transport responses are synthetic.
import test from 'node:test';
import assert from 'node:assert/strict';
import {createConfidentialTransport,transportEvidence} from '../../integrations/terminal3/confidential_transport.mjs';
import {ReadOnlyT3Boundary,T3BoundaryError} from '../../integrations/terminal3/sdk_boundary.mjs';
const BASE='https://cn-api.sg.testnet.t3n.terminal3.io';
function setup(change={}) {
 const calls=[];
 const sdk={
  fetchTrustedManifest:async(env,opts)=>{calls.push({kind:'manifest',env,opts});return {rtmr1_allowlist:['synthetic'],source:{manifest_version:200},...change.anchor};},
  createAttestedTlsFetch:opts=>{calls.push({kind:'builder',opts});return async(url,options)=>{calls.push({kind:'attested',url,options});if(change.fail)throw Error('synthetic-private-key must not leak');return new Response('{}');};},
 };
 return {calls,sdk};
}
test('signed manifest floor and official attested TLS wrapper precede credentialed requests',async()=>{
 const {sdk,calls}=setup();const fetch=await createConfidentialTransport({minimumManifestVersion:199},{sdk});
 assert.deepEqual(calls.map(x=>x.kind),['manifest','builder']);
 assert.equal(calls[0].env,'testnet');assert.equal(calls[0].opts.minVersion,199);
 assert.equal(calls[1].opts.timeoutMs,5000);assert.equal('ca' in calls[1].opts,false);
 await fetch(BASE+'/api/discover',{method:'POST',redirect:'manual',headers:{'X-T3N-Api-Key':'synthetic'}});
 assert.equal(calls[2].kind,'attested');const evidence=transportEvidence(fetch);
 assert.equal(evidence.tls_key_attestation_verified,false); // Never convert injected SDK into live evidence.
 assert.equal(evidence.manifest_version,200);assert.equal(evidence.transport,'synthetic-attested-sdk');
});
test('missing invalid or rolled-back floor fails closed',async()=>{
 for(const minimumManifestVersion of [undefined,0,-1,1.5,'199',NaN]){const {sdk,calls}=setup();await assert.rejects(createConfidentialTransport({minimumManifestVersion},{sdk}));assert.equal(calls.length,0);}
 const {sdk}=setup({anchor:{source:{manifest_version:198}}});await assert.rejects(createConfidentialTransport({minimumManifestVersion:199},{sdk}));
});
test('unsafe malformed or unmeasured anchors cannot build credentialed transport',async()=>{
 for(const anchor of [{unsafe_trust_server:true},{rtmr1_allowlist:[]},{source:null},{source:{manifest_version:'200'}}]){const {sdk,calls}=setup({anchor});await assert.rejects(createConfidentialTransport({minimumManifestVersion:199},{sdk}));assert.equal(calls.filter(x=>x.kind==='builder').length,0);}
});
test('only exact Node Testnet discovery path with no redirects is allowed',async()=>{
 const {sdk,calls}=setup();const fetch=await createConfidentialTransport({minimumManifestVersion:199},{sdk});
 for(const [url,options] of [[BASE+'/api/invoke',{method:'POST',redirect:'manual'}],[BASE+'/api/discover',{method:'GET',redirect:'manual'}],[BASE+'/api/discover',{method:'POST',redirect:'follow'}],['https://evil.test/api/discover',{method:'POST',redirect:'manual'}],[BASE+':443/api/discover',{method:'POST',redirect:'manual'}]])await assert.rejects(fetch(url,options));
 assert.equal(calls.filter(x=>x.kind==='attested').length,0);
});
test('failed attestation cannot fall back to plain fetch or expose exception',async()=>{
 const {sdk,calls}=setup({fail:true});const fetch=await createConfidentialTransport({minimumManifestVersion:199},{sdk});
 await assert.rejects(fetch(BASE+'/api/discover',{method:'POST',redirect:'manual'}),e=>!String(e).includes('synthetic-private-key'));
 assert.equal(calls.filter(x=>x.kind==='attested').length,1);assert.equal(transportEvidence(fetch).tls_key_attestation_verified,false);
});
test('raw global fetch is rejected before sending an agent key',()=>{
 assert.throws(()=>new ReadOnlyT3Boundary({apiKey:'t3n_key_synthetic.fake',policy:{expected_agent_did:'did:t3n:'+'a'.repeat(40),organization_did:'did:t3n:'+'b'.repeat(40),expires_at:2000000000}}),T3BoundaryError);
});
test('unknown or caller-mutated transport metadata never asserts verified TLS',async()=>{
 assert.equal(transportEvidence(async()=>{}).tls_key_attestation_verified,false);
 const {sdk}=setup();const fetch=await createConfidentialTransport({minimumManifestVersion:199},{sdk});
 const first=transportEvidence(fetch);first.tls_key_attestation_verified=true;
 assert.equal(transportEvidence(fetch).tls_key_attestation_verified,false);
});

test('caller cancellation is honored before a credentialed transport call',async()=>{
 const {sdk,calls}=setup();const fetch=await createConfidentialTransport({minimumManifestVersion:199},{sdk});
 const controller=new AbortController();controller.abort();
 await assert.rejects(fetch(BASE+'/api/discover',{method:'POST',redirect:'manual',signal:controller.signal}));
 assert.equal(calls.filter(x=>x.kind==='attested').length,0);
});
test('manifest and ignored-signal request promises cannot hold the caller indefinitely',async(t)=>{
 const timer=globalThis.setTimeout;t.mock.method(globalThis,'setTimeout',(fn,ms,...args)=>timer(fn,[7000,10000].includes(ms)?5:ms,...args));
 const a=setup();a.sdk.fetchTrustedManifest=()=>new Promise(()=>{});
 await assert.rejects(createConfidentialTransport({minimumManifestVersion:199},{sdk:a.sdk}));
 assert.equal(a.calls.length,0);
 const b=setup();b.sdk.createAttestedTlsFetch=()=>()=>new Promise(()=>{});
 const fetch=await createConfidentialTransport({minimumManifestVersion:199},{sdk:b.sdk});
 await assert.rejects(fetch(BASE+'/api/discover',{method:'POST',redirect:'manual'}));
});
test('browser contexts cannot accidentally use SDK plain-fetch fallback',async()=>{
 const saved=globalThis.window;
 try {globalThis.window={};const {sdk,calls}=setup();await assert.rejects(createConfidentialTransport({minimumManifestVersion:199},{sdk}));assert.equal(calls.length,0);}
 finally {if(saved===undefined)delete globalThis.window;else globalThis.window=saved;}
});

import {EventEmitter} from 'node:events';
import {readTrustedManifest} from '../../integrations/terminal3/manifest_loader.mjs';
test('manifest worker receives only floor, no environment credential or Node injection flags',async()=>{
 let captured,worker;
 const task=readTrustedManifest(199,{workerFactory:(url,options)=>{captured={url,options};worker=new EventEmitter();worker.terminate=async()=>{worker.terminated=true;};return worker;}});
 assert.equal(captured.url.pathname.endsWith('/integrations/terminal3/manifest_worker.mjs'),true);
 assert.deepEqual(captured.options.env,{});assert.deepEqual(captured.options.execArgv,[]);
 assert.deepEqual(captured.options.workerData,{minimumManifestVersion:199});
 worker.emit('message',{ok:true,anchor:{source:{manifest_version:200}}});assert.deepEqual(await task,{source:{manifest_version:200}});assert.equal(worker.terminated,true);
});
test('public manifest timeout/error/exit terminate the isolated worker without leaking output',async(t)=>{
 const timer=globalThis.setTimeout;t.mock.method(globalThis,'setTimeout',(fn,ms,...args)=>timer(fn,ms===10000?5:ms,...args));
 for(const failure of ['timeout','error','exit','message']){
  let worker;const task=readTrustedManifest(199,{workerFactory:()=>{worker=new EventEmitter();worker.terminate=async()=>{worker.terminated=true;};return worker;}});
  if(failure!=='timeout')worker.emit(failure,failure==='message'?{ok:false}:Error('synthetic-sensitive-error'));
  await assert.rejects(task,e=>!String(e).includes('synthetic-sensitive-error'));assert.equal(worker.terminated,true);
 }
 let calls=0;await assert.rejects(readTrustedManifest(0,{workerFactory:()=>{calls++;}}));assert.equal(calls,0);
});

import {publicManifestFetch} from '../../integrations/terminal3/manifest_fetch.mjs';
test('isolated public manifest fetch strips all caller credential/redirect options',async()=>{
 let sent;const fetch=publicManifestFetch(async(url,options)=>{sent={url,options};return new Response('{"synthetic":true}');});
 const result=await fetch('https://cn-api.sg.testnet.t3n.terminal3.io/api/trust-manifest',{headers:{Authorization:'synthetic-sensitive'},redirect:'follow'});
 assert.deepEqual(await result.json(),{synthetic:true});assert.deepEqual(sent.options.headers,{accept:'application/json'});assert.equal(sent.options.redirect,'manual');assert.ok(sent.options.signal);
 for(const url of ['https://evil.test/api/trust-manifest','http://cn-api.sg.testnet.t3n.terminal3.io/api/trust-manifest'])await assert.rejects(fetch(url));
 await assert.rejects(fetch(sent.url,{method:'POST'}));
});
test('public manifest response has an actual 64KiB read cap',async()=>{
 for(const length of [65536,65537]){
  let canceled=false;const fetch=publicManifestFetch(async()=>new Response(new ReadableStream({start(controller){controller.enqueue(new Uint8Array(length));controller.close();},cancel(){canceled=true;}})));
  const task=fetch('https://cn-api.sg.testnet.t3n.terminal3.io/api/trust-manifest');
  if(length===65536)assert.equal((await (await task).arrayBuffer()).byteLength,65536);else await assert.rejects(task);
 }
 const missing=publicManifestFetch(async()=>new Response(null));await assert.rejects(missing('https://cn-api.sg.testnet.t3n.terminal3.io/api/trust-manifest'));
});

function mockWorker(){const worker=new EventEmitter();worker.terminate=async()=>{};return worker;}
test('parent keeps accepted manifest version across worker replacements',async()=>{
 const pending=[];const factory=(_url,opts)=>{const worker=mockWorker();pending.push({worker,opts});return worker;};
 const a=readTrustedManifest(1,{workerFactory:factory});pending[0].worker.emit('message',{ok:true,anchor:{source:{manifest_version:200}}});await a;
 const b=readTrustedManifest(1,{workerFactory:factory});assert.equal(pending[1].opts.workerData.minimumManifestVersion,200);pending[1].worker.emit('message',{ok:true,anchor:{source:{manifest_version:199}}});await assert.rejects(b);
});
test('concurrent older manifest cannot complete after newer accepted result',async()=>{
 const workers=[];const factory=()=>{const w=mockWorker();workers.push(w);return w;};
 const old=readTrustedManifest(1,{workerFactory:factory}),fresh=readTrustedManifest(1,{workerFactory:factory});
 workers[1].emit('message',{ok:true,anchor:{source:{manifest_version:200}}});await fresh;
 workers[0].emit('message',{ok:true,anchor:{source:{manifest_version:199}}});await assert.rejects(old);
});
