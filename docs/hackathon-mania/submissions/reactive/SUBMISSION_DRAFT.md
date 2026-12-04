# Draft — not submitted

**Title:** DealPilotAI Reactive PriceGuard

**Track:** Reactive Meets AI

**Problem:** A useful commerce event should trigger a permission-scoped catalog
comparison without giving an AI model authority over a merchant's prices or funds.

**Implemented:** PriceGuard contracts, receipt correlation and an optional
durable merchant-scoped AI worker with replay, quota and recovery safeguards.
The model's result is grounded in published merchant catalog data. An event does
not automatically buy anything.

**Current code candidate:** `9fcea60`, local on `hackathon-mania`. Includes a
reproduced unsigned-plan inspector, fixed-service debt/reserves/pricing views,
private operator workspace, browser-compatible local setup and explicit zero-stock
service presentation. Python dependencies include the reviewed0.4.7 HTML cleaner
security patch. Independent scoped review accepts these increments; exact test
results and remaining gates are in TEST_REPORT.md. This candidate is not yet
published at the public branch URL below.

The main application now has explicit read-only history registration via a
separate restricted database role, with shared session/tenant controls. It is
disabled hosted and does not start a wallet or model worker. Local full2515passes
and Reactive592overlapping passes support engineering verification only.

**Current limitation:** Local contract/PostgreSQL/synthetic workflow verification
exists. Genuine deployed correlated transactions, mapped authentic offerings,
associated actual AI execution, public recording and the matching public candidate
remain missing. The initialized local source-kit catalog is explicitly an
evaluation reference with ordering/payment disabled; commercial offerings need
their own merchant commitments. Do not submit this draft as a completed runtime entry.

Source: https://github.com/RafalW3bCraft/DealPilotAI/tree/hackathon-mania

Public platform: https://ifdeal.tech — the optional Reactive worker is not deployed
there. No qualifying workflow demo/video/transaction URL is available yet.
