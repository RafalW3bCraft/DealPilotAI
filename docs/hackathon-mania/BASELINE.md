# Delivery baseline — 2026-11-20

Initial working tree: clean `hackathon-mania`, `76c0b1df9de90aa82ae2b2ecd383f45ab75cc574`. The supplied baseline `0f24820e647059e0508e3e5345f717ef9c83158a` is an ancestor, 18 commits behind. After fetching origin, `origin/hackathon-mania` was `503884308a2c55f28844b51f224dfc56b5ff5aee`, an ancestor of local HEAD (local ahead 16, remote ahead 0). No integration was necessary. `main` is checked out separately and has a pre-existing `.env.example` change; it was not modified.

The project-local ECC Cursor adapter already exists. See [ECC setup](ECC_SETUP.md). Its verification-loop, security-review and production-audit guidance informed this checkpoint; hooks were not run. [Upstream ECC](https://github.com/affaan-m/ECC) documents the Cursor project-local target. No installation or update was performed.

The initial suite, started before the CMC changes, reported 597 passed, 10 skipped, 84% overall coverage, with 16 warnings. It used Python 3.13 and disabled dotenv and AI provider credentials; PostgreSQL was not configured for this run. Compilation, `pip check` and Ruff passed. `pip_audit -r requirements.lock` found no known vulnerabilities. This is a local baseline, not evidence of remote CI or production readiness.
