# Who can approve a check

| Principal | Authority to verify | Explicit exclusion |
|---|---|---|
| Shopper | Current verified website account, buyer-owned hold, exact commitment and explicit consent | An email match or pasted DID cannot link two accounts. |
| Policy owner | Authenticated subject on Terminal 3, owner-only `store` and `forget` | No delegated write or deletion. |
| Agent | Authenticated, pinned agent DID with only `check`, unexpired delegation and the correct tenant, component and commitment | No wildcard, broad grant, unrelated tenant, arbitrary price or checkout permission. |
| Merchant staff | Their own organization’s commercial records | No authority over the buyer’s private budget. |

The [consent service](../../../../commerce/terminal3_consent.py) checks website ownership. The [dispatcher](../../../../commerce/terminal3_dispatch.py) expects verified access from a trusted adapter. Before wiring one, establish the website-to-DID link through a provider-authenticated challenge bound to the current session and tenant. Confirm expiry, revocation and grant scope at invocation and again before disclosing a result. This binding is pending. A local consent receipt alone grants no Terminal 3 rights.
