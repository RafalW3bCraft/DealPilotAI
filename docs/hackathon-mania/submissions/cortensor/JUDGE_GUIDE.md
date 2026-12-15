# Reproduce the catalog advisor

A buyer asks for a reading lamp under $20. OpenMinion calls the read-only catalog tool. The model selects an item, and DealPilotAI checks the selection against the observed tool result before calculating a merchant-priced quote. The real recorded example selected `TEST-LAMP` at **$12.50 USD** in an isolated sample catalog.

## Watch and inspect

1. Play the [narrated recording](assets/DealPilotAI-Cortensor.mp4). The first 110.8 seconds preserve the sequence of the 27 November CLI recording. A closing card gives the reproduction path. [English captions and transcript](assets/captions.en.vtt)
2. Check the [recording evidence](../../evidence/cortensor_recording_2026-11-27.json). Look for `catalog_tool_observed: true`, `model_backed: true`, `finalization_status: final_answer`, three provider requests and process exit zero.
3. Compare the [first successful run](../../evidence/cortensor_hybrid_2026-11-27.json), [independent repeat](../../evidence/cortensor_hybrid_repeat_2026-11-27.json), and [earlier failed selection](../../evidence/cortensor_model_2026-11-27.json). The failure also contains a valid catalog price. Its `verified: false` explains why a price alone does not demonstrate agent execution.
4. Read [Building Blocks Tested and What We Learned](BUILDING_BLOCKS_AND_LEARNINGS.md) for the tool-encoding and finalization findings. See the [release gate](FINAL_RELEASE_GATE.md) for exact source and verification scopes.

## Check the package without credentials

From the checkout root, run the standard-library checker with Python 3.13 or 3.14. It verifies the shipped source, guide, film, captions, historical hosted records and two December CPU runs. A missing or altered public artifact fails the check. The ignored original WebM is optional in a public clone. Maintainers can require it with `--require-original`. Checksums establish consistency with this revision; the actual model evidence is linked above.

```sh
python3 scripts/verify_cortensor_package.py
```

## Run the current candidate locally

From the reviewed checkout root, use Python 3.13 or 3.14. This installs the application's supported Cortensor and test dependency profiles. The tests exercise the real SDK against loopback responses and require no provider credential.

```sh
python3.13 -m venv .venv
. .venv/bin/activate
requirements_path="$(mktemp)"
python scripts/project_requirements.py --profile dev --profile cortensor > "$requirements_path"
python -m pip install -r "$requirements_path"
rm "$requirements_path"
python -m pip check
PYTHON_DOTENV_DISABLED=1 python -m pytest -q \
  tests/commerce/test_cortensor.py tests/commerce/test_cortensor_output.py \
  tests/security/test_cortensor_diagnostics.py tests/security/test_cortensor_smoke_guard.py \
  tests/integration/test_cortensor_sdk_contract.py
```

## Local CPU compatibility check

The local profile runs the same agent and isolated catalog through a server on 127.0.0.1. It uses a temporary SDK home, sends no hosted credential and rejects redirects. Choose a model server you control. The following example uses [llama.cpp build 13171](https://github.com/ggml-org/llama.cpp/releases/tag/b13171) and [Qwen3 0.6B Q8_0](https://huggingface.co/Qwen/Qwen3-0.6B-GGUF/tree/23749fefcc72300e3a2ad315e1317431b06b590a). Use the upstream downloads and compare the digests in the [run record](../../evidence/cortensor_local_2026-12-15.json). The weights and server are external dependencies.

Start the server in a private environment with the weights in the current directory and the extracted binaries on your path.

```sh
llama-server --host 127.0.0.1 --port 18943 -m Qwen3-0.6B-Q8_0.gguf \
  --alias Qwen/Qwen3-0.6B --ctx-size 16384 --parallel 1 --threads 3 \
  --threads-batch 3 --n-gpu-layers 0 --jinja --temp 0 --seed 7
```

From a second terminal, activate the Python environment above and run the following command at the checkout root.

```sh
PYTHON_DOTENV_DISABLED=1 python scripts/cortensor_model_smoke.py \
  --local-port 18943 --local-model Qwen/Qwen3-0.6B --llama-cpp
```

The model alias must match every response. In the llama.cpp profile, OpenMinion uses its text tool-call protocol. The first grammar constrains the envelope. The model writes the tool name and request. The second grammar constrains the answer and permits successful, incomplete and blocked finalization. A format reminder asks the local model to copy the identifier from the observed tool result or abstain. Neither grammar includes a catalog identifier or a price. The hosted profile retains hybrid tool calling and receives no extra local instructions. The SDK must execute the actual tool and the application rechecks pricing. Check the exit status and `verified` field before interpreting a quote. A valid-looking fallback can appear after a failed run. The two December runs took 155 and 139 seconds with other tests running. Runtime varies with hardware. Stop your test server with Ctrl+C when finished.

## Hosted inference used for the film

Use an authorized Featherless account with access to the chosen compatible model. In an ignored private file, configure the API key and model using the variable names shown in the [run script](../../../../scripts/cortensor_model_smoke.py). For the original example the model was `Qwen/Qwen3.8-27B`. The following invocation can consume quota. Run it once and inspect the exit code and JSON before deciding whether another run is appropriate.

```sh
python scripts/cortensor_model_smoke.py --live --env-file .env
```

A successful live run must report observed tool execution, typed completion, an accepted SKU and a quote within budget. Failures are preserved as failures. The command uses a fresh temporary SDK home and an allowlisted, capped transport. The evidence contains no wallet approval, inventory change or payment.

## Source tour

| Question | Source |
|---|---|
| What can the agent call? | [OpenMinion agent, read-only tool registration, execution and diagnostics](../../../../integrations/cortensor/advisor.py) |
| Why is a particular SKU accepted? | [Tool-trace, SKU, strict JSON and budget validation](../../../../integrations/cortensor/output.py) |
| Who supplies the price? | [Application catalog and quote tools](../../../../ai/tools.py) |
| What limits model use? | [Opt-in run, isolated child process, provider allowlist and six-request cap](../../../../scripts/cortensor_model_smoke.py) |
| How are provider differences exercised? | [Loopback SDK contract tests](../../../../tests/integration/test_cortensor_sdk_contract.py) |

The existing commerce platform and its quote engine predate this work. The competition contribution is the OpenMinion procurement workflow, its validation and transport controls, and the documented developer findings. Project code uses the repository MIT license. OpenMinion is a separately installed Apache-2.0 dependency.
