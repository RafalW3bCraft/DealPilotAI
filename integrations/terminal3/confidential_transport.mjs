/** Internal Node-only official SDK TLS attestation. No unsafe/plain fallback.
 * This allows discovery only; a successful quote is not permission to invoke.
 */
import * as officialSDK from '@terminal3/t3n-sdk';
import {readTrustedManifest} from './manifest_loader.mjs';
const BASE='https://cn-api.sg.testnet.t3n.terminal3.io';
const evidence=new WeakMap();
const unavailable=()=>new Error('Terminal 3 confidential transport unavailable');
async function bounded(promise,milliseconds) {
  let timer;
  try {return await Promise.race([promise,new Promise((_,reject)=>{
    timer=setTimeout(()=>reject(unavailable()),milliseconds);
  })]);} finally {clearTimeout(timer);}
}

export async function createConfidentialTransport({minimumManifestVersion}, {sdk=officialSDK}={}) {
  if(typeof process==='undefined' || !process.versions?.node || typeof window!=='undefined'
      || !Number.isSafeInteger(minimumManifestVersion) || minimumManifestVersion<=0) throw unavailable();
  try {
    // The signed public manifest contains no credential. A persisted caller floor
    // is mandatory: SDK's own per-process cache alone cannot protect restarts.
    const anchor=sdk===officialSDK ? await readTrustedManifest(minimumManifestVersion)
      : await bounded(sdk.fetchTrustedManifest('testnet',{minVersion:minimumManifestVersion}),10000);
    if(!anchor || anchor.unsafe_trust_server===true || !Array.isArray(anchor.rtmr1_allowlist)
        || !anchor.rtmr1_allowlist.length || anchor.rtmr1_allowlist.some(v=>typeof v!=='string'||!v)
        || !Number.isSafeInteger(anchor.source?.manifest_version)
        || anchor.source.manifest_version<minimumManifestVersion) throw unavailable();
    const official=sdk===officialSDK;
    const attested=sdk.createAttestedTlsFetch({trustAnchor:anchor,timeoutMs:5000});
    let accepted=false;
    const fetch=async(url,options)=>{
      try {
        if(url!==BASE+'/api/discover' || options?.method!=='POST' || options.redirect!=='manual') throw unavailable();
        // SDK performs credential-free nonce/quote/TLS-certificate verification
        // before relaying a credential, then pins that TLS key. No custom CA.
        const deadline=AbortSignal.timeout(7000);
        const signal=options.signal ? AbortSignal.any([options.signal,deadline]) : deadline;
        signal.throwIfAborted();
        const response=await bounded(attested(url,{...options,signal}),7000);
        accepted=true;
        return response;
      } catch {throw unavailable();} // No raw response, credential or quote in errors.
    };
    evidence.set(fetch,()=>({transport:official?'official-testnet-attested-tls':'synthetic-attested-sdk',
      tls_key_attestation_verified:official&&accepted,
      cluster_membership_verified:false,manifest_version:anchor.source.manifest_version}));
    return fetch;
  } catch {throw unavailable();}
}

export function transportEvidence(fetch) {
  return evidence.get(fetch)?.() ?? {transport:'injected-fetch',tls_key_attestation_verified:false,
    cluster_membership_verified:false,manifest_version:null};
}
