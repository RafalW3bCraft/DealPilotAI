# Reactive PriceGuard: interactive completion runbook

As of 2 December 2026 UTC. Track: **Reactive Meets AI**. This runbook updates the
30 November implementation plan; it does not certify a completed submission or
production release. We will take one reviewed wallet action at a time.

## Verified starting point

- Branch `hackathon-mania`, source `25055c0`, runtime implementation `cf21614`.
  Fresh fetch shows HEAD and `origin/hackathon-mania` agree. That observation is
  not a claim that this session published the source or that hosting runs it.
- Historical candidate verification: 2,397 passed, five live opt-in skips,
  89.08% overall lines and 94 browser cases on actual Python 3.14.9. No new full
  run is implied by today's documentation and product-artifact changes.
- Today, HTTPS health/readiness return 200; hosted catalog contains zero items;
  unsigned `/workspace` redirects to account sign-in.
- Operator confirmed wallet `0x8C885F09623149d94771F79a9bc3E316a8b5889C`.
  Fresh fixed-endpoint read-only checks verify Base Sepolia 84532, Lasna 5318007
  and Unichain Sepolia 1301. Native balances and pending nonces are zero on all
  three. A funded Aevum wallet does not imply gas on these other chains.
- Old local port 5061 is not listening. Temporary test/runtime files are absent;
  private profile configuration remains. Locate any retained database/snapshot
  before recovery; do not reset a journal, reuse uncertain nonces or fabricate
  prior execution. The persistent Python 3.14 verification environment remains.
- No actual Reactive deployment, full loop or associated model result exists in
  the recorded evidence. Public payments remain disabled.

## 1. Merchant and source-code product

Operator chose **an unpublished hosted draft**, using the existing verified login.
No second Firebase identity, invented email, shared password or email-based role
link is needed. Proposed store: `DealPilot Web Studio (Temporary)`; URL name:
`dealpilot-web-studio`. Reuse a suitable existing store instead of duplicating it.

An actual original source artifact is prepared at
`docs/pilot/offerings/bundles/dealpilot-website-webapp-source.zip`, with editable
files under `docs/pilot/offerings/kits/website-webapp-starter/` and the project MIT
notice. It contains a responsive static studio page and a working local project-
brief builder, not a hosted web app, authentication system or crypto checkout.
It is nonexclusive open source; describe any later commercial delivery honestly.

Import `docs/pilot/offerings/website-webapp-draft.csv` through the existing CSV
preview/import flow after entering the correct merchant workspace. Matching JSON
is also provided. The product is `DP-WEB-SOURCE-001`, category **Websites and web
apps**, service type, zero physical stock, inactive and not accepting orders.
USD 9 is a proposed evaluation value, not an approved commercial price or promise.
No deadline, support SLA or delivery channel is invented.

Manual sequence:

1. Sign in at `https://ifdeal.tech/workspace` with the verified existing account.
2. Open the appropriate store, or send the named application above. Report its
   actual state. If pending, review it at `/owner` as the current platform owner;
   any approval is an explicit owner action, separate from product publication.
3. Open **Manage store → Preview and import catalog CSV**, select the draft CSV,
   inspect the preview and confirm only this inactive product. If a matching SKU
   already exists, stop and inspect its version; do not overwrite it blindly.
4. Confirm the private workspace shows the draft and the public catalog still
   excludes it. Leave **Published** and **Accept requests** off.

No hosted organization/product write has been performed by this preparation.
Manual actions will be recorded only after the operator confirms their result.

## 2. Required code/profile work before using this offering in Reactive

Update4December: the availability correction is implemented locally at `4a5a6b4`,
with79 focused passes/85.98% selected lines+branches and independent64-test scoped
acceptance. Final actual3.14.9 full regression passes2,411 tests/5 live opt-in skips,
89.05% overall lines and94 browser cases. Actual runtime activation remains separate.
[Evidence](evidence/reactive_services_2026-12-04.json). The original problem and
required behavior below explain the change; isolated profile recovery is still open.

The present Reactive advisor checks positive physical stock at both the adapter
and operating/publication boundaries. Consequently it rejects legitimate
zero-stock services. Do not work around this with invented physical inventory.

Implement a focused regression-backed change using the catalog's `available`
semantics: goods need actual available stock; services need active publication
and an accepting-orders state. Preserve USD validation, tenant/SKU/version binding,
post-model rechecks, provider caps and all authorization/replay invariants. Test
inactive services, closed requests, revoked membership and changes during model
execution. PriceGuard produces advice only; it must not request delivery or pay.

The hosted offering stays a draft. If used for the demonstration, prepare a
separate clearly labelled local evaluation copy with explicit sample semantics
and no public checkout. Recover/recreate the isolated runtime as an explicit new
test generation, retaining the old configuration and any recoverable history.
Do not overwrite the old cable manifest or commercial records at startup.

## 3. Fund and independently inspect the test wallet

Update4December: the wallet has1tQDAY and5tUSD8 on **Aevum44005**. Base Sepolia,
Unichain Sepolia and Lasna still show0native gas. The earlier QDay Discord faucet
claim therefore matches Aevum funding, not the selected Reactive networks. The
organizer links this [official Reactive community](https://discord.com/invite/SaZAfkgZhj)
for support; no Discord Base-gas faucet command has been independently verified.
The same organizer now confirms **5December20:00UTC** as the actual cutoff:
[final checklist](https://blog.reactive.network/reactive-omni-buildathon-last-push-before-the-finish-line/).

Use the confirmed public address only. First request free Base Sepolia ETH from
an [officially listed faucet](https://docs.base.org/get-started/get-funds) and
Unichain Sepolia ETH from an [officially listed faucet](https://developers.uniswap.org/docs/unichain/tools/faucets).
Check each selected chain in the wallet and independently reread balances.

Lasna uses lREACT. Its [official faucet instructions](https://dev.reactive.network/reactive-mainnet)
include a transfer of Sepolia test ETH. That transaction needs its own concrete
amount/network/recipient/gas review and explicit wallet approval. Do not treat
funding confirmation or this plan as approval for an unspecified transfer.
Never send a seed/private key to the app, chat or a shell command.

## 4. Prepare the exact deployment plan, then review it together

Recompile with the pinned Omni library and compiler. Prepare the existing six
unsigned intents: origin, reactive and callback deployments, destination setter,
reactive reserve funding and callback reserve funding. Verify actual pending
nonces, EOA identity, chain IDs, constructor arguments, predicted CREATE addresses,
calldata, gas, reserves/debt, system/proxy configuration and current L2 surcharge
behavior. Retain source/artifact digests and per-chain aggregate allowances.

The wallet journal validates a supplied preflight report; it does not authenticate
asserted booleans. Produce genuine independent observations before approval.
Unsupported nonzero operator-fee configurations must stop activation; never
silence the guard. L2 surcharge estimates are not network-enforced hard caps.
Show the exact reviewable manifest and cost/reserve limits before requesting
approval. Do not enable the signing UI merely because a wallet has a balance.

## 5. Execute and verify each actual transaction

The operator signs through the reviewed browser wallet. Retain UNKNOWN before
prompting and treat a returned hash as unverified. After each step, inspect its
actual canonical transaction/receipt, sender, nonce, chain, address, runtime and
fees. Refresh the reviewed preflight before the next step. On rejection, timeout,
network/account change or ambiguity: stop and inspect the retained journal. No
automatic resend, replacement transaction or absence-based recovery.

After deployment verification, prepare a separate exact `trip` event transaction
with the reviewed SKU hash and reference/observed cents. These are operator-
generated evaluation signals, not a live market-price feed. Verify the actual
origin event → Lasna reactive execution → Unichain callback. Record all three
hashes/log indices and runtime pins; connectivity or a local EVM test is not proof.

## 6. Authorize real inference and demonstrate recovery

Review exact provider/model, mapped catalog versions, maximum attempts, expiry
and provider cost limit. Save an expiring retained grant only after approval.
Use at most two attempts per organization per UTC day, counting failures and
uncertain outcomes. Use the bounded foreground worker and record its genuine
useful nonfallback result. The model cannot set merchant prices, pay or fulfill.

Show the result in the private verified-session workspace. Replaying/restarting
must retain the result without another model debit. Distinguish historical output
from fresh canonical verification. If a second loop is approved, respect the
origin's 60-second timestamp cooldown and the retained attempt allowance.

## 7. Submit the completed Reactive entry

The [organizer announcement](https://blog.reactive.network/reactive-omni-buildathon-thirty-days-to-find-out-what-one-second-buys/)
confirms a 5 December end date and requires actual reactive/callback transactions,
runtime AI, public open-source code, deployed addresses, full-loop hashes and a
video under three minutes. Entries without the actual transaction loop are not
scored further. The previously supplied portal text converts to **5 December,
20:00 UTC**, but the controlling portal cutoff still needs confirmation.

After genuine execution: freeze the exact candidate; finish affected/full/contract
checks and independent review; verify public source and sanitized evidence; record
and review the real walkthrough; prepare the exact form. Publication, any hosted
rollout, video upload and actual submission are separate concrete operator actions.
Only retain a submission URL/receipt after the form genuinely succeeds. Production
operations and live-money readiness remain separate from hackathon qualification.

## 8. Telegraph and remaining events

[Telegraph's current rules](https://hackathon.telegraphprotocol.com/rules) explicitly
close Season II on **1 December 2026, 23:59 UTC**. It is now closed. Separate
December challenges do not extend that season; inspect their actual announcements
and eligibility before planning a new submission. Continue reusable engineering,
but never label a late Season II entry eligible without organizer acceptance.

After Reactive, check the named December opportunity for Telegraph. CMC, QDay,
Cortensor and Terminal 3 retain their own access/evidence/deadline gates in the
submission dashboard. AlgoBharat remains eligibility-dependent; BCH stays closed;
Flagsmith remains submitted by operator confirmation and frozen.
