# Draft form content — Track 01

**Title:** DealPilotAI — Experiment-Driven Commerce

**Problem:** A recommendation card can show a useful product without explaining
how its proposed basket fits a shopper's budget. We want a measurable way to test
that presentation while keeping pricing and purchasing authority deterministic.

**Solution:** One real Flagsmith Experimentation A/B test in an existing Flask
commerce application. Control uses the existing recommendation cards; treatment
adds server-calculated catalog prices, budget, basket total and remaining budget.
The conversion is successful quote creation, not an attempted click or payment.

**Flagsmith integration:** Official Python SDK 6.3.0, keyed multivariate variation,
50/50 allocation, pseudonymous identity, browser render acknowledgment, server
quote-success events, real self-hosted PostgreSQL warehouse and actual result
computation. Durable claims protect against retries, crashes and double counting.

**Evidence:** See LIVE_EVIDENCE.md and RESULTS.html for observed counts, timestamps,
provider analysis and limitations. We use clearly labelled synthetic traffic with
scenario selection independent of assignment. We do not claim human preference,
statistical significance, adoption, business uplift or verified payments.

**Prior work:** Existing commerce and AI platform reused; NEW_WORK.md identifies
new Flagsmith contributions. The optional evaluation remains separate from the
hosted merchant storefront and public financial controls.

**Links to supply after approval:** public candidate branch/commit, package README,
actual working video URL and optional reproducible local setup. No public demo or
video URL is invented. Signed-in registration/form completion remains operator work.
