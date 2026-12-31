# Who can approve a check

| Principal | Authority to verify | Explicit exclusion |
|---|---|---|
| Shopper | Current verified website account, buyer-owned hold, exact commitment and explicit consent | An email match or pasted DID cannot link two accounts. |
| Policy owner | Authenticated subject on Terminal 3, owner-only `store` and `forget` | No delegated write or deletion. |
| Agent | Authenticated, pinned agent DID with only `check`, unexpired delegation and the correct tenant, component and commitment | No wildcard, broad grant, unrelated tenant, arbitrary price or checkout permission. |
| Merchant staff | Their own organization’s commercial records | No authority over the buyer’s private budget. |

The [consent service](../../../../commerce/terminal3_consent.py) checks website ownership. The [dispatcher](../../../../commerce/terminal3_dispatch.py) expects verified access from a trusted adapter. Before wiring one, establish the website-to-DID link through a provider-authenticated challenge bound to the current session and tenant. Confirm expiry, revocation and grant scope at invocation and again before disclosing a result. This binding is pending. A local consent receipt alone grants no Terminal 3 rights.

## Current boundary

The [web review](../../../../web/terminal3_review.py) authenticates the buyer, reads current consent and checks the persisted session version. Separate HMAC purposes bind the review and the future owner login. A fresh login requires another review. Only the quote reference and masked agent fingerprint appear on the page.

The [SDK helper](../../../../integrations/terminal3/owner_session.mjs) requires a trusted bridge and a previously verified expected owner DID. It checks the website binding repeatedly, including after the exchange, verifies the SDK session ID and subject, and bounds login by 120 seconds or the remaining grant window. It refuses a stale or mismatched state or nonce. [Member inspection](../../../../integrations/terminal3/member_delegation.mjs) requires one version-pinned check grant for the agent, no extra scopes, no host access and a window of at most one hour. This is an observation only. Both invocation and payment flags stay false.

The bridge is unconnected. Before enabling it, register the approved redirect, protect one-use state and PKCE, verify issuer, signature, audience and nonce, and establish the initial owner association through authenticated proof. Verify effective organization permissions, map ownership, on-provider grant semantics and revocation separately. A lookup cannot substitute for authority at execution time.

The [official member-delegation instructions](https://docs.terminal3.io/developers/adk/get-started/member-delegation) distinguish agent authentication, the data owner's grant and organization authority. A raw policy replacement can erase other grants. This release only inspects the document. It never rewrites or clears it.
