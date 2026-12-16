# QDay local verification report — 10 December 2026 UTC

Source HEAD: `35b0d3f1d9e4a0aa603197a2d764458ecc10a412` on `hackathon-mania`, plus inherited
uncommitted QDay preparation and this documentation/media increment. Exact source
fingerprints/commands are in [packaging evidence](../../evidence/qday_submission_packaging_2026-12-10.json).
This is local verification, not remote CI or target acceptance.

| Check | Result |
|---|---|
| Python compilation | Exit 0: Aevum, commerce, web and commerce/integration/E2E tests |
| Configured Ruff | Exit 0, all checks passed; configured rule scope preserved |
| Dependency consistency | Exit 0, no broken requirements |
| Focused regression | **463 passed,0 failed,0 skipped,2 warnings,333.56 s** |
| Browser subset | 21 cases within 463; matching local Chromium, synthetic boundaries |
| Local contract/ABI/replay/atomicity | Exit 0, solc 0.8.39, disposable EDR; not Aevum |
| Unsigned deploy planner | Exit 0, broadcast=false; runtime pin matches prior build |
| Actual capture helper | 1 passed in 20.57 s;8 PNG files, separate from regression count |
| Read-only RPC | chain 44005, official token code 1496 bytes, decimals 6; no writes |
| Secret scanner | Gitleaks 8.30.1 exit 1: two occurrences of one reviewed public token-runtime digest; 0 unresolved credentials |
| Final diff review | Exit 0 after whitespace correction; runtime/activation untouched in this increment |
| Types/coverage/full regression | Not rerun; no project-wide type gate or new coverage percentage claimed |
| ElevenLabs audio | BLOCKED: connection/scopes confirmed, generation tools absent; no audio generated |
| Hosted/Aevum payment acceptance | NOT PERFORMED; separately authorized activation/run required |

## Exact test command

Run with the pinned verified Python 3.14.9 environment. `TEST_POSTGRES_URL` points
privately to the existing expendable loopback `dealpilot_test` database; unique
schemas are created/cleaned. Provider credentials and dotenv loading are disabled.
The task-local runner loads the private URL without printing it.

```bash
PYTHON_DOTENV_DISABLED=1 python -m pytest -q tests/commerce/test_aevum.py tests/commerce/test_aevum_bound_invoices.py tests/commerce/test_aevum_shared_replay.py tests/commerce/test_aevum_invoice_protocol.py tests/commerce/test_aevum_router_dispatch.py tests/commerce/test_qday_deployment_plan.py tests/commerce/test_qday_offering_gates.py tests/commerce/test_qday_offering_terms_draft.py tests/security/test_qday_checkout_config.py tests/security/test_qday_rpc_budget.py tests/integration/test_aevum_journal_postgres.py tests/integration/test_aevum_wallet_proofs_postgres.py tests/integration/test_qday_goods_orders_postgres.py tests/integration/test_qday_checkout_http.py tests/e2e/test_qday_checkout.py tests/e2e/test_qday_wallet_controls.py tests/e2e/test_qday_wallet_connection.py tests/commerce/test_web_routes.py tests/e2e/test_storefront_recovery.py::test_disabled_checkout_is_explained_and_controls_are_disabled tests/e2e/test_storefront_recovery.py::test_empty_selection_keyboard_focus_and_ai_network_error tests/e2e/test_storefront_recovery.py::test_expired_cart_can_be_requoted_without_losing_items tests/e2e/test_storefront_recovery.py::test_assistant_popup_recommends_and_closes_with_escape tests/e2e/test_storefront_recovery.py::test_assistant_selections_follow_catalog_and_other_assistant
```

Actual executable:
`/home/watcher/.cache/dealpilot-verification/reactive-secure-314-dec04/bin/python`.
Additional exact commands:

```bash
python -m compileall -q integrations/aevum commerce web tests/commerce tests/integration tests/e2e
python -m ruff check .
python -m pip check
QDAY_TEST_PYTHON=<verified-python> PYTHON_DOTENV_DISABLED=1 npm --prefix integrations/aevum test
node scripts/plan_qday_deploy.cjs > /tmp/qday-unsigned-plan.json
git diff --check
```

The read-only RPC requests are `eth_chainId`, `eth_blockNumber`, `eth_getCode`
and `eth_call(decimals)`. Token SHA256:
`631d41fff4e5478a8f19ecdbbb60bd8bf3ed344ba21c85a1f1ee539cfcb8b3b8`.
The initial scanner matched this public digest in the draft policy. The final
scan also matches its repetition in this report: two occurrences of the same
public value, equal to the actual runtime recomputation. No finding was suppressed and no scanner allowlist changed.

## Evidence boundaries and corrections

Real local PostgreSQL, signatures, Flask and Chromium are combined with synthetic
identity/wallet/RPC data. Source tests may execute local simulated payment calls;
no actual wallet broadcast occurred. Media capture stops at unsigned instructions.
Offline assistant ranking is deterministic; this pass calls no real model.

Two regression warnings concern legacy `datetime.utcnow()` deprecation. An initial
capture helper failed because platform fixture configuration leaked into the
independent sample-storefront profile. Explicit local profile settings fixed it;
no assertion or application security control was weakened. Its successful rerun
is separate from the463product checks. Initial diff whitespace failures were fixed.

Invoice captures intentionally retain the test clock 2023 and fixture SKU-1 /
2 tUSD8. The existing fixture header mentions PayPal demo mode. These are labeled
regression visuals, not the final activated QDay candidate or executed plant invoice.

The ECC Chrome tool reported a missing Google Chrome stable executable; matching
Playwright Chromium performed the local capture/checks instead. Skills were used;
no nonexistent ECC command, hook or independent reviewer is claimed.

No production, merchant-pilot or whole-submission acceptance follows. Remaining
operator gates are [tracked explicitly](SUBMISSION_CHECKLIST.md).
