# Terminal 3 Build+Scale · DoraHacks form copy

## Project name

DealPilotAI — Private Procurement Agent

## One-line pitch

Check whether a supplier quote fits a buyer’s private budget without telling the shopping assistant how much the buyer can spend.

## Description

A supplier offers an item for $12.50. A procurement assistant needs to know whether the quote qualifies. Giving the assistant the entire budget would also reveal the buyer’s negotiating limit.

DealPilotAI fixes the merchant, item, quantity, price and expiry before the buyer opts in. The assistant can ask one question about that quote. A Rust WebAssembly component returns a yes or no tied to the original quote. Changing the price requires a fresh review. Neither outcome creates an order or authorizes payment.

The video follows a buyer saving and withdrawing consent. Separate local runs of the compiled component show how a one-cent difference changes the answer. Retrying the request reuses the recorded result. Withdrawing consent hides that result, and revoking the test permission blocks a new call.

## How we use Terminal 3

We provisioned an organization and private agent on Terminal 3 Testnet and integrated the official SDK. The component uses host-provided identities and delegated functions to restrict access. We exercised it with a controlled local host, Flask and PostgreSQL. The public Testnet connection did not pass TLS attestation. We kept confidential inputs off that connection. The demonstrated decisions are local.

## Intended users and traction

Our first users would be small procurement teams comparing supplier quotes. We have not run an external pilot. We have no verified participant, credit, retention or social engagement figures to report. The next evaluation will measure return use and whether the comparison helped consenting buyers make a decision.

## Existing work

DealPilotAI’s catalog, account system and inventory holds predate this integration. The new work covers quote-specific consent, the private comparison component, SDK checks, withdrawal, retry handling and evidence reconciliation.

## Links for the operator

- [Repository](https://github.com/RafalW3bCraft/DealPilotAI) · [Reviewed source revision](https://github.com/RafalW3bCraft/DealPilotAI/tree/90bc8cfafd98503fd7d7be3b147d2f251e683460)
- [Judge guide and reproduction steps](https://github.com/RafalW3bCraft/DealPilotAI/blob/hackathon-mania/docs/hackathon-mania/submissions/terminal3/JUDGE_GUIDE.md) · [Review brief](https://github.com/RafalW3bCraft/DealPilotAI/blob/hackathon-mania/docs/hackathon-mania/submissions/terminal3/assets/DealPilotAI-Terminal3-review.pdf)
- [Browser playback](https://cdn.jsdelivr.net/gh/RafalW3bCraft/DealPilotAI@ba1d8010b2a6383a9249b3e68f3225d510c39c9d/docs/hackathon-mania/submissions/terminal3/assets/DealPilotAI-Terminal3.mp4) · [Video upload instructions](VIDEO_UPLOAD.md)

The entrant reports that the video field requires a supported host. Enter the hosted watch URL after checking access while signed out. Keep the direct MP4 as a backup. Do not present the storefront as a deployed private comparison. Replace the traction paragraph only when permissioned measurements exist. Save the public Build link after submitting through [DoraHacks](https://dorahacks.io/hackathon/t3-build-scale-grant/detail).
