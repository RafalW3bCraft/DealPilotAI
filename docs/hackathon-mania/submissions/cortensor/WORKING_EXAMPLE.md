# Reading lamp under $20

Start with the [judge setup](JUDGE_GUIDE.md#run-the-current-candidate-locally) and [CPU server](JUDGE_GUIDE.md#local-cpu-compatibility-check). The CLI supplies the question “A reading desk lamp below twenty dollars” and a separate decimal ceiling of `20.00`. It never consumes an existing shopper session.

```sh
PYTHON_DOTENV_DISABLED=1 python scripts/cortensor_model_smoke.py \
  --local-port 18943 --local-model Qwen/Qwen3-0.6B --llama-cpp
```

**Expected observations.** Check the exit code first. Both [December executions](../../evidence/cortensor_local_2026-12-15.json) exited zero, with `verified`, `model_backed` and `catalog_tool_observed` true. The SDK reported `final_answer`. The quote for one `TEST-LAMP` was $12.50 USD, leaving $7.50 of budget. The example tests grounding with one eligible product. It does not benchmark comparative ranking or actual shopper preferences.

For the counterexample, compare `earlier_diagnostic_attempts` in the same record. A $12.50 fallback appeared even without a tool call. Only the verified runs demonstrate model-backed selection. If a new run exits nonzero, retain the failure and check the server alias, connection, timeout and tool trace before repeating.
