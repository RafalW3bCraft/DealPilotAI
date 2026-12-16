/**
 * Restricted, read-only second check over an existing, independently attested
 * organization reviewer session. Never supply a browser client or start a login
 * here. Neither the SDK log nor an activity match proves a charge or consent.
 */
import {T3nClient} from '@terminal3/t3n-sdk';
import {createHash, createHmac} from 'node:crypto';

const did = value => typeof value === 'string' && /^did:t3n:[0-9a-f]{40}$/.test(value);
const hex = value => typeof value === 'string' && /^[0-9a-f]{64}$/.test(value);
const natural = value => Number.isSafeInteger(value) && value >= 0;
function check(ok) {
  if (!ok) throw new Error('Activity review unavailable');
}

// inputs use the same exclusive upper bound and HMAC convention as MEASUREMENT.md.
// SDK ranges are inclusive milliseconds, while its sequence cursor is inclusive.
export async function reviewActivity(client, scope, pilotKey, claims) {
  let key, timer;
  try {
    check(typeof T3nClient.prototype.getActivityLog === 'function');
    const {actor, org, reviewer, contract, start, end} = scope;
    check([actor,org,reviewer].every(did) && new Set([actor,org,reviewer]).size === 3);
    check(typeof contract === 'string' && /^z:[a-f0-9]{40}:[a-zA-Z0-9][a-zA-Z0-9_-]{0,63}$/.test(contract));
    check(natural(start) && natural(end) && start < end && end * 1000 <= Date.now());
    check(Buffer.isBuffer(pilotKey) && pilotKey.length === 32);
    key = Buffer.from(pilotKey);
    check(Array.isArray(claims) && claims.length > 0 && claims.length <= 10000);
    const wanted = new Map();
    for (const {activity_digest, subject_hmac, executed_at} of claims) {
      check(hex(activity_digest) && !wanted.has(activity_digest) && hex(subject_hmac)
        && natural(executed_at) && executed_at >= start && executed_at < end);
      wanted.set(activity_digest, {subject_hmac, executed_at});
    }
    const count = wanted.size;
    const session = client.getSessionId()?.value;
    function current() {
      check(typeof session === 'string' && session.length > 0 && client.isAuthenticated() === true
        && client.getSessionId()?.value === session && client.getDid()?.value === reviewer);
    }
    const filters = {from_ms:start*1000,to_ms:end*1000-1,limit:200,caller_type:'agent',
      outcome:'success',did:actor,contract,function:'check'};
    const deadline = new Promise((_,reject)=>{timer=setTimeout(reject,30000);});
    const seen = new Set();
    let cursor;
    for (let page=0; page<50; page++) {
      current();
      const opts = cursor === undefined ? {...filters} : {...filters,before_seq:cursor};
      const report = await Promise.race([client.getActivityLog(opts),deadline]);
      current();
      check(Array.isArray(report.entries) && report.entries.length <= filters.limit);
      let previous;
      for (const row of report.entries) {
        check(natural(row.seq_no) && (cursor === undefined || row.seq_no <= cursor)
          && (previous === undefined || row.seq_no < previous));
        previous = row.seq_no;
        check(row.org === org && row.caller_type === 'agent' && row.outcome === 'success'
          && natural(row.timestamp_ms) && row.timestamp_ms >= filters.from_ms
          && row.timestamp_ms <= filters.to_ms && hex(row.hash) && !seen.has(row.hash));
        seen.add(row.hash);
        const digest = createHash('sha256').update(row.hash,'ascii').digest('hex');
        const claim = wanted.get(digest);
        // The SDK's contract and function filters use substrings. Its DID filter
        // can match either side. Never credit a near match or a node-started call.
        if (!claim) continue;
        check(row.actor === actor && row.contract === contract && row.function === 'check'
          && row.origin === undefined && did(row.on_behalf_of)
          && ![actor,org,reviewer].includes(row.on_behalf_of)
          && Math.floor(row.timestamp_ms/1000) === claim.executed_at
          && createHmac('sha256',key).update(row.on_behalf_of).digest('hex') === claim.subject_hmac);
        wanted.delete(digest);
      }
      const next = report.next_seq;
      if (next === null) {
        check(wanted.size === 0);
        return Object.freeze({matched_checks:count, publishable:false, credits_verified:false});
      }
      check(natural(next) && (cursor === undefined || next < cursor)
        && (previous === undefined || next < previous));
      cursor = next;
    }
    throw new Error();
  } catch {
    throw new Error('Activity review unavailable');
  } finally {
    clearTimeout(timer);
    key?.fill(0);
  }
}
