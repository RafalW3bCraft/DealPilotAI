# One quote, one decision

[Watch the local demonstration](assets/DealPilotAI-Terminal3.mp4) · [English WebVTT](assets/DealPilotAI-Terminal3.en.vtt) · [Original ElevenLabs track](assets/DealPilotAI-Terminal3-narration.mp3)

The edit runs 1 minute 31.4 seconds. The browser recording at 0:15 shows the local consent page. The graphics from 0:33 summarize two separate [compiled component runs](../../evidence/terminal3_local_workflow_2026-12-16.json) with synthetic identities and a controlled host. At 1:13 the film distinguishes actual Testnet provisioning from pending execution. The voice track uses ElevenLabs throughout.

## Recorded narration

A supplier quotes you twelve dollars and fifty cents. Does that fit your budget? And why should a shopping assistant have to know how much you can spend?

Deal Pilot AI asks a smaller question. Does this exact quote fit the buyer’s private limit?

Here’s the buyer’s side. The store sets the price and holds the item. Before giving consent, I can check the merchant, the quantity, the agent, and when the quote expires.

I choose one comparison. When I come back, my choice is still there. I can withdraw it without placing an order.

Now, let’s look inside the comparison. We built a Rust component for Terminal Three and ran the compiled Web Assembly locally, with test identities and storage.

The component checks the authorized agent and the exact quote. It returns a yes or a no, tied to that quote. The spending limit stays out of the answer.

In the first run, the quote fits. In a separate run, the same price exceeds the test budget by just one cent. This time, the answer is no.

What if permission changes? After withdrawal, the application withholds the earlier result. When we revoke the test agent’s access, the component refuses the call. Neither run takes a payment.

We’ve provisioned a private agent on Terminal Three. The test network hasn’t passed our connection checks, so these are local results. We’re keeping private data off that connection.

That’s the control buyers get. One quote, one decision, and the freedom to walk away.

## Next recording after protected execution

**Hold final grant recording until an attested check and permissioned evidence exist.** Confirm a video limit in the signed-in portal. The following two-minute sequence is a production plan.

| Time | Record | Narration focus |
|---|---|---|
| 0:00–0:20 | One approved quote with redacted identity | The buyer wants to screen a purchase without revealing a confidential limit. |
| 0:20–0:45 | Subject consent, expiration, agent, exact operation and revocation option | The grant covers one fixed comparison. |
| 0:45–1:10 | Verified component identity and allowed result for that commitment | Show the returned decision and sanitized correlation record. Keep private input off screen. |
| 1:10–1:35 | A separately authorized over-budget case and a revoked delegation | Explain the difference between a valid negative decision and an authorization denial. |
| 1:35–2:00 | Buyer-only result, unchanged merchant payment state and reconciled usage | Report only measured pilot usage with permission. Show the reproduction link. |

Never substitute native test output for the hosted sequence. Exclude private policies, contact information, cookies, account pages and raw logs from the recording.

The [local preview](assets/local-consent.mp4) documents only the consent sequence with a test identity. Its sidebar labels the scope throughout. It is silent with English on-screen explanations and [captions](assets/local-consent.en.vtt). Keep it separate from the protected demonstration.
