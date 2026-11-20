# Telegraph submission working package

**Status: blocked; do not submit.** Registration is user-confirmed; eligibility and acceptance are separate. [Official rules](https://hackathon.telegraphprotocol.com/rules) target December 1, 23:59 UTC and allow disclosed reuse. The existing DealPilot baseline predates the event; disclose the relevant commits and distinguish the new authorization, purchase and recommendation work.

Architecture: Flask shopping workflow → explicit actor/merchant/workflow spending grant → atomic reserved attempt → one testnet x402 signature → separate settlement and consumption evidence → catalog-filtered reference recommendation. Checkout catalog prices remain authoritative. Spending remains disabled and the production workflow has no independent chain verifier.

Evidence still required: genuine authorized testnet purchase; trusted chain and Telegraph receipt correlation with replay-safe transfer identity; actual result whose recommendation changes due to purchased information; crash/restart recovery; exact commit and reproducible setup. Current automated tests use fabricated provider/chain data. They do not establish settlement.

Draft demonstration: establish budget and grant, request a reference, show the independently verified receipt and actual cost, compare affordable catalog items, restart and recover the same result without another payment. Include refusal of an expired grant and a pending-review example. None of the genuine payment steps has been completed.

Checklist: [ ] authoritative rules and exact deadline [ ] new-work/reuse disclosure [ ] autonomous bounded paid purchase [ ] independent verified evidence [ ] meaningful output [ ] durable recovery [ ] tests and security review [ ] 2–5 minute reproducible demo [ ] public submission and required repository checks. No public submission is authorized yet.
