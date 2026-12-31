/** Internal, opt-in owner-session inspection. No web route or background login.
 * The trusted site bridge must own the OIDC redirect, PKCE and one-use state
 * store, validate issuer/audience/signature/nonce, and recheck the website
 * session, tenant and active consent. Never take a DID or grant from a form.
 */
import {randomBytes} from 'node:crypto';
import {T3nClient, loadWasmComponent, createOidcAuthInput} from '@terminal3/t3n-sdk';
import {readTrustedManifest} from './manifest_loader.mjs';
import {reviewMemberDelegation, validateGrantPolicy} from './member_delegation.mjs';

const unavailable = () => new Error('Terminal 3 owner session unavailable');
function requireValid(condition) {
  if (!condition) throw unavailable();
}

async function openAttested(floor) {
  requireValid(typeof window === 'undefined' && process.versions?.node);
  const anchor = await readTrustedManifest(floor);
  requireValid(anchor.unsafe_trust_server !== true && anchor.source?.manifest_version >= floor
    && [anchor.expected_peer_ids, anchor.rtmr1_allowlist].every(v => Array.isArray(v) && v.length));
  // Providing a custom transport would disable the SDK's TLS attestation.
  const silent = () => {};
  const logger = {debug:silent, info:silent, warn:silent, error:silent};
  return new T3nClient({
    baseUrl:'https://cn-api.sg.testnet.t3n.terminal3.io',
    attestedTls:true, trustAnchor:anchor, timeout:5000, logger,
    wasmComponent:await loadWasmComponent({logger}),
  });
}

const clock = () => Math.floor(Date.now()/1000);

// An observation cannot be replayed as authority. The binding is computed by
// the server over the authenticated session, buyer, tenant, quote and policy.
export async function inspectOwnerSession(scope, bridge, {open=openAttested, now=clock}={}) {
  const controller = new AbortController();
  let timer;
  try {
    const {binding,subject,provider,minimumManifestVersion:floor} = scope;
    const grant = Object.freeze({...scope.grant});
    const start = now();
    validateGrantPolicy(grant, start);
    requireValid(Number.isSafeInteger(floor) && floor > 0
      && typeof binding === 'string' && /^[0-9a-f]{64}$/.test(binding)
      && typeof subject === 'string' && /^did:t3n:[0-9a-f]{40}$/.test(subject)
      && subject !== grant.agent_did && typeof provider === 'string'
      && /^[a-zA-Z0-9_-]{1,64}$/.test(provider));
    const deadline = Math.min(grant.valid_until_secs, start+120);
    const {signal} = controller;
    async function current() {
      signal.throwIfAborted();
      const actual = await bridge.currentBinding(signal);
      const time = now();
      requireValid(!signal.aborted && actual === binding && Number.isSafeInteger(time)
        && start <= time && time < deadline);
    }
    async function inspect() {
      await current();
      const client = await open(floor);
      await current();
      const handshake = await client.handshake();
      const sessionId = handshake.sessionId?.value;
      requireValid(handshake.authenticated === false && handshake.did == null
        && typeof sessionId === 'string' && sessionId.length > 0);
      const sameSession = () => requireValid(client.getSessionId()?.value === sessionId);
      sameSession();
      await current();
      let requested = false, exchanged = false;
      const auth = createOidcAuthInput({provider, getIdToken:async nonce => {
        requireValid(!requested && typeof nonce === 'string' && nonce.length >= 16 && nonce.length <= 512);
        sameSession();
        requested = true;
        await current();
        const state = randomBytes(32).toString('hex');
        const reply = await bridge.exchange({nonce, state, provider, signal});
        await current();
        requireValid(reply.state === state && reply.binding === binding && reply.nonce === nonce
          && typeof reply.idToken === 'string' && reply.idToken.length > 0 && reply.idToken.length <= 16384);
        sameSession();
        exchanged = true;
        return reply.idToken;
      }});
      const did = await client.authenticate(auth);
      requireValid(exchanged && did?.value === subject);
      await current();
      sameSession();
      requireValid(client.isAuthenticated() === true && client.getDid()?.value === subject);
      const document = await client.getMemberDelegation();
      await current();
      sameSession();
      requireValid(client.isAuthenticated() === true && client.getDid()?.value === subject);
      const observation = reviewMemberDelegation(document, grant, now());
      return Object.freeze({source: open === openAttested && now === clock
        ? 'testnet-owner-session' : 'controlled-session', ...observation});
    }
    const timeout = new Promise((_,reject)=>{
      timer = setTimeout(()=>reject(unavailable()), (deadline-start)*1000);
    });
    return await Promise.race([inspect(), timeout]);
  } catch {
    // Provider exceptions can contain token data or private session context.
    throw unavailable();
  } finally {
    clearTimeout(timer);
    controller.abort();
  }
}
