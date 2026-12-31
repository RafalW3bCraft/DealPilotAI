# Verification

**Publication branch.** This branch applies the CMC changes to the already-public DealPilotAI source at `ce102c3` and uses the same `lxml-html-clean` 0.4.7 dependency pin as the development verification. The CMC, AI, platform, staging refusal and shop regression suite passed **162 tests** here. The earlier broad suite and live capture used the development commits recorded below and in the evidence.

**PASS for local engineering.** Runtime and tests at `ca31729`. The broad suite ran on Python 3.13.5 with canonical requirements, disposable PostgreSQL 17.12 and Playwright Chromium in a clean local checkout.

| Gate | Result | Scope |
| --- | --- | --- |
| Plan and RED | **PASS** | Initial suite, 11 expected failures and one staging pass. Additional degradation regression, five expected failures. |
| GREEN and focused tests | **PASS** | 139 passed, including both Flask routes. Changed executable lines 110/112 (98.21%), above the 80% target. |
| Build | **PASS** | `python -m compileall -q ai integrations/coinmarketcap web`. |
| Types | **PASS** | `python -m mypy --follow-imports=silent ai/market_context.py ai/agent.py ai/tools.py web/market_references.py`. |
| Lint | **PASS** | Ruff checked `ai`, `integrations/coinmarketcap`, the three changed web modules, and the advisor, CMC and platform test targets. |
| Broad test suite | **PASS** | 2,526 passed, 7 skipped, 44 warnings in 52m 42s, including 94 browser cases. Line coverage across `ai`, `integrations/coinmarketcap`, and `web` was 87% rounded. Five opt-in live cases and two offline Reactive compiler cases requiring pinned Node/library setup were skipped. |
| Browser rehearsal | **PASS** | Loopback shop and panel, CMC enabled and disabled, with replayed evidence and a recording provider. The demo upload remains operator-owned. |
| Live CMC and model | **PASS** | A live loopback browser reused one authenticated BTC/USD HTTP 200 response, received a real Featherless completion, and displayed USD 18.50 and USD 12.99 catalog prices. |
| Submission media | **PASS** | Probed and decoded the 54-second narrated MP4 with English captions, checked the poster and browser replay frames, and verified the asset checksums. |
| Security | **PASS** | Gitleaks on the candidate commits and staged package, and a credential-value grep of the tracked tree plus CMC files, found zero leaks. Staging refusal and catalog price authority passed. |
| Diff and package | **PASS** | `git diff --check`, all 18 Markdown deliverables, local links, acceptance JSON, and five live-evidence source checksums passed. Review covered inputs, grounding, cache sharing, payments and staging. |

[Test report](TEST_REPORT.md) · [Live evidence](LIVE_EVIDENCE.md) · [Media assets](ASSETS.md) · [Operator checklist](SUBMISSION_CHECKLIST.md)
