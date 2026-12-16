/** Internal review of ownerClient.getMemberDelegation() on a trusted session.
 * The document contains no owner identity. The adapter must independently
 * authenticate the subject and verify ownership, organization, agent and the
 * deployed component. Never accept this document or the policy from a browser.
 */
const DID = /^did:t3n:[a-f0-9]{40}$/;
const CONTRACT = /^z:[0-9a-f]{40}:[a-zA-Z0-9][a-zA-Z0-9_-]{0,63}$/;
const VERSION = /^(?:0|[1-9][0-9]{0,4})(?:\.(?:0|[1-9][0-9]{0,4})){2}$/;
const WINDOW = ['valid_from_secs', 'valid_until_secs'];
const EXPECTED = ['agent_did', 'contract_id', 'contract_version', ...WINDOW];
const GRANT = ['grantee', 'contract_id', 'function', 'scopes', 'version_req', 'allowed_hosts', 'window'];

function requireCheck(condition) {
  if (!condition) throw new Error('Terminal 3 member delegation unavailable');
}

function exactFields(row, fields) {
  return row !== null && typeof row === 'object' && Object.getPrototypeOf(row) === Object.prototype
    && Object.keys(row).length === fields.length && fields.every(key => Object.hasOwn(row, key));
}

function empty(value) {
  return Array.isArray(value) && value.length === 0;
}

function active(window, now) {
  const {valid_from_secs: start, valid_until_secs: end} = window;
  return Number.isSafeInteger(start) && Number.isSafeInteger(end)
    && start > 0 && start <= now && now < end && end - start <= 3600;
}

/** Compare a current SDK snapshot with server-pinned terms for one KV-only check.
 * Unrelated grantees keep their grants. The selected agent must have exactly one
 * grant. Discovery is document-wide, so a nonempty list expands access too.
 * A plain semver string can be interpreted as a compatible range. Require the
 * explicit equality comparator and verify provider support before activation.
 */
export function validateGrantPolicy(expected, nowSecs) {
  requireCheck(exactFields(expected, EXPECTED) && Number.isSafeInteger(nowSecs)
    && active(expected, nowSecs)
    && typeof expected.agent_did === 'string' && DID.test(expected.agent_did)
    && typeof expected.contract_id === 'string' && CONTRACT.test(expected.contract_id)
    && typeof expected.contract_version === 'string' && VERSION.test(expected.contract_version));
}

export function reviewMemberDelegation(document, expected, nowSecs) {
  validateGrantPolicy(expected, nowSecs);
  requireCheck(exactFields(document, ['grants', 'discover_dids']) && empty(document.discover_dids)
    && Array.isArray(document.grants) && document.grants.length <= 256);

  let matched;
  for (const row of document.grants) {
    requireCheck(typeof row?.grantee === 'string' && DID.test(row.grantee));
    if (row.grantee !== expected.agent_did) continue;
    requireCheck(!matched && exactFields(row, GRANT)
      && row.contract_id === expected.contract_id && row.function === 'check'
      && row.version_req === '=' + expected.contract_version
      && empty(row.scopes) && empty(row.allowed_hosts)
      && exactFields(row.window, WINDOW) && active(row.window, nowSecs)
      && row.window.valid_from_secs >= expected.valid_from_secs
      && row.window.valid_until_secs <= expected.valid_until_secs);
    matched = row;
  }
  requireCheck(matched);
  return Object.freeze({
    member_grant_observed: true, expires_at: matched.window.valid_until_secs,
    invocation_authorized: false, payment_authorized: false,
  });
}
