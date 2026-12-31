# DealPilotAI at Build with CMC Round 2

**Track** — AI Agents and Automation

**Submission status** — **BLOCKED** pending operator and organizer gates

**Deadline** — 9 December 2026, 23:59 UTC (6:59 p.m. EST). [Official rules](https://coinmarketcap.com/api/resources/api-hackathon-2026-11/)

A shopper can ask for a desk organizer under a BTC budget. DealPilotAI uses a fresh, attributed CoinMarketCap reference to select USD-priced catalog candidates and sends those candidates and the reference to the shopping model. The server reads merchant prices and stock when grounding the result. Proposed cart lines carry SKU and quantity, and their totals use merchant prices.

The 9 December live browser run made one authenticated BTC/USD request to `GET https://pro-api.coinmarketcap.com/v3/cryptocurrency/quotes/latest`. The advisor reused the quote, received a real model completion via Featherless, and grounded the result at merchant prices. Registration is operator-confirmed, and the key matches published Startup plan limits. The CMC client originated before the round. The market-to-model workflow and submission assets are the disclosed round additions. [Evidence](LIVE_EVIDENCE.md) · [Originality timeline](NEW_WORK.md)

- Review the [54-second narrated demo](assets/DEMO.mp4), [captions](assets/DEMO.srt), and [poster](assets/DEMO_POSTER.png). Run the workflow locally using the [demo script](DEMO_SCRIPT.md) or the [judge guide](JUDGE_GUIDE.md).
- Review the [implementation](IMPLEMENTATION.md), [architecture](ARCHITECTURE.md), and [security notes](SECURITY_NOTES.md).
- Follow the [submission checklist](SUBMISSION_CHECKLIST.md), [DoraHacks draft](SUBMISSION_DRAFT.md), and [X draft](SOCIAL_DRAFT.md).
- Review the [rules](RULES.md), [track requirements](TRACK_REQUIREMENTS.md), and [eligibility disclosure](ELIGIBILITY.md).
- Check [test results](TEST_REPORT.md), [verification](VERIFICATION.md), and the [final handoff](FINAL_HANDOFF.md).
