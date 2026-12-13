/** Official stateless SDK discovery only. No invoke, grant write or funds.
 * Internal operator component: a DID or configuration object is not a login.
 * HTTPS/API authentication is not a hardware-enclave attestation claim.
 */
import { discoverWhoami, discoverDescribeFunction, discoverCheckDelegation, NODE_URLS }
  from '@terminal3/t3n-client';
import {transportEvidence} from './confidential_transport.mjs';

const DID = /^did:t3n:[0-9a-f]{40}$/;
const FIELDS = ['expected_agent_did','organization_did','subject_did','contract_id',
  'contract_version','function_name','scopes','expires_at'];
const IDENTITY_FIELDS = ['expected_agent_did','organization_did','expires_at'];
const METHODS = new Set(['whoami','describe.function','delegation.check']);
const BASE = 'https://cn-api.sg.testnet.t3n.terminal3.io';

async function abortable(promise,signal) {
  if(!signal || signal.aborted) {
    void Promise.resolve(promise).catch(()=>{});
    throw new T3BoundaryError('READ_BUDGET');
  }
  let listener;
  const aborted=new Promise((_,reject)=>{
    listener=()=>reject(new T3BoundaryError('READ_BUDGET'));
    signal.addEventListener('abort',listener,{once:true});
  });
  try { return await Promise.race([promise,aborted]); }
  finally {signal.removeEventListener('abort',listener);}
}

export class T3BoundaryError extends Error {
  constructor(code) { super(`Terminal 3 inspection unavailable (${code})`); this.name='T3BoundaryError'; }
}

function validatePolicy(policy) {
  const keys=policy?Object.keys(policy).sort().join():'';
  const identityOnly=keys===[...IDENTITY_FIELDS].sort().join();
  if (!policy || (!identityOnly && keys!==[...FIELDS].sort().join())
      || !['expected_agent_did','organization_did'].every(key=>typeof policy[key]==='string' && DID.test(policy[key]))
      || !Number.isSafeInteger(policy.expires_at) || policy.expires_at<=0) {
    throw new T3BoundaryError('CONFIG_INVALID');
  }
  if(identityOnly) return Object.freeze({...policy});
  if (typeof policy.subject_did!=='string' || !DID.test(policy.subject_did)
      || typeof policy.contract_id!=='string' || !/^z:[a-zA-Z0-9_-]{1,64}:[a-zA-Z0-9][a-zA-Z0-9_-]{0,63}$/.test(policy.contract_id)
      || typeof policy.contract_version!=='string' || !/^\d{1,5}\.\d{1,5}\.\d{1,5}$/.test(policy.contract_version)
      || typeof policy.function_name!=='string' || !/^[a-z][a-z0-9_-]{0,63}$/.test(policy.function_name)
      || /pay|capture|transfer|checkout|refund|delete|grant|revoke/i.test(policy.function_name)
      || !Array.isArray(policy.scopes) || policy.scopes.length > 20
      || policy.scopes.some(scope=>typeof scope!=='string' || !/^[a-zA-Z0-9][a-zA-Z0-9_.:/-]{0,127}$/.test(scope))
      || new Set(policy.scopes).size !== policy.scopes.length) {
    throw new T3BoundaryError('CONFIG_INVALID');
  }
  return Object.freeze({...policy,scopes:Object.freeze([...policy.scopes])});
}

export class ReadOnlyT3Boundary {
  #apiKey; #policy; #fetch; #now; #transport;
  constructor({apiKey,policy}, {fetchImpl=globalThis.fetch,now=()=>Math.floor(Date.now()/1000)}={}) {
    // Org-owned API keys are distinct from the tenant's wallet-style login key.
    if (typeof apiKey!=='string' || !/^t3n_key_[A-Za-z0-9_-]{1,128}\.[A-Za-z0-9_-]{1,1024}$/.test(apiKey)
        || typeof fetchImpl!=='function' || fetchImpl===globalThis.fetch || typeof now!=='function'
        || NODE_URLS.testnet!==BASE) throw new T3BoundaryError('CONFIG_INVALID');
    this.#apiKey=apiKey;
    this.#policy=validatePolicy(policy);
    this.#fetch=fetchImpl;
    this.#now=now;
    this.#transport=transportEvidence(fetchImpl).transport;
  }

  #active() {
    const now=this.#now();
    if(!Number.isSafeInteger(now) || now<0 || now>=this.#policy.expires_at) throw new T3BoundaryError('POLICY_EXPIRED');
    return now;
  }

  #reader() {
    const started=performance.now();
    let count=0;
    // SDK supplies HTTPS, no-redirect and abort handling. Add method/host/body bounds.
    const bounded=async(url,options)=>{
      this.#active();
      if (url!==BASE+'/api/discover' || options.method!=='POST' || options.redirect!=='manual'
          || !METHODS.has(JSON.parse(options.body).method) || ++count>3
          || performance.now()-started>=15000) throw new T3BoundaryError('READ_BUDGET');
      const response=await abortable(this.#fetch(url,options),options.signal);
      const reader=response.body?.getReader();
      if(!reader) throw new T3BoundaryError('REMOTE_INVALID');
      const chunks=[];
      let length=0;
      try {
        while(true) {
          const {done,value}=await abortable(reader.read(),options.signal);
          if(done) break;
          length+=value.byteLength;
          if(length>65536 || performance.now()-started>=15000) throw new T3BoundaryError('READ_BUDGET');
          chunks.push(value);
        }
      } catch(error) {
        // A hostile custom stream can also stall cancellation. Never wait for it.
        void reader.cancel().catch(()=>{});
        throw error;
      } finally { reader.releaseLock(); }
      this.#active();
      if(performance.now()-started>=15000) throw new T3BoundaryError('READ_BUDGET');
      return new Response(new Blob(chunks), {status:response.status,headers:response.headers});
    };
    return {baseUrl:BASE,apiKey:this.#apiKey,timeoutMs:5000,fetch:bounded};
  }

  async #identity(options) {
    const response=await discoverWhoami(options);
    const p=this.#policy;
    if (!response || typeof response.did!=='string' || !DID.test(response.did)
        || response.did!==p.expected_agent_did || !Array.isArray(response.organisations)
        || response.organisations.length>32 || response.organisations.some(org=>typeof org!=='string' || !DID.test(org))
        || !response.organisations.includes(p.organization_did)) throw new T3BoundaryError('IDENTITY_MISMATCH');
    // owner is mutable/best-effort and is deliberately never used for authority.
    // Membership does not prove that this org owns the configured z: contract.
    return {did:response.did,credential_organization_did:p.organization_did};
  }

  #metadata() {
    const observedAt=this.#active();
    const transport=transportEvidence(this.#fetch);
    return {sdk_called:true,sdk_package:'@terminal3/t3n-client',sdk_version:'0.8.0',
      transport:this.#transport,environment:'testnet',observed_at_seconds:observedAt,
      hardware_attestation_verified:transport.tls_key_attestation_verified,
      tls_key_attestation_verified:transport.tls_key_attestation_verified,
      cluster_membership_verified:false,manifest_version:transport.manifest_version,
      contract_ownership_verified:false,
      invocation_authorized:false,payment_authorized:false};
  }

  async identity() {
    try {
      this.#active();
      const identity=await this.#identity(this.#reader());
      return {...identity,...this.#metadata()};
    } catch(error) {
      if(error instanceof T3BoundaryError) throw error;
      throw new T3BoundaryError('REMOTE_UNAVAILABLE');
    }
  }

  async inspect() {
    try {
      this.#active();
      if(!Object.hasOwn(this.#policy,'contract_id')) throw new T3BoundaryError('CONFIG_INVALID');
      const options=this.#reader(), p=this.#policy;
      const identity=await this.#identity(options);
      const description=await discoverDescribeFunction(options,
        {contract:p.contract_id,version:p.contract_version,function:p.function_name});
      if (!description || description.contract!==p.contract_id || description.version!==p.contract_version
          || description.descriptor?.name!==p.function_name || description.descriptor.mutates!==false) {
        throw new T3BoundaryError('DESCRIPTOR_INVALID');
      }
      const verdict=await discoverCheckDelegation(options,
        {contract:p.contract_id,pii_did:p.subject_did,functions:[p.function_name],scopes:[...p.scopes]});
      if (!verdict || verdict.authorised!==true || verdict.disclosed!==true
          || !Array.isArray(verdict.missing) || verdict.missing.length!==0
          || !Array.isArray(verdict.satisfied) || verdict.satisfied.length!==2
          || !['member_delegation','org_delegation'].every(kind=>{
            const matches=verdict.satisfied.filter(entry=>entry && entry.grant===kind);
            return matches.length===1 && matches[0].contract===p.contract_id
              && Array.isArray(matches[0].functions) && matches[0].functions.length===1
              && matches[0].functions[0]===p.function_name
              && Array.isArray(matches[0].scopes) && matches[0].scopes.length===p.scopes.length
              && p.scopes.every(scope=>matches[0].scopes.includes(scope));
          })) throw new T3BoundaryError('DELEGATION_DENIED');
      // This is an observation, never a reusable authorization token for a later call.
      return {...identity,...this.#metadata(),contract_id:p.contract_id,
        contract_version:p.contract_version,function_name:p.function_name,
        observed_authorised:true,subject_did:p.subject_did,scopes:[...p.scopes]};
    } catch(error) {
      if(error instanceof T3BoundaryError) throw error;
      throw new T3BoundaryError('REMOTE_UNAVAILABLE');
    }
  }
}
