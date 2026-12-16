# Local browser demo

The upload-ready demo is a 54-second narrated browser replay of the verified live CMC-and-model run. For a fresh operator recording, allow about 10 minutes after dependencies are installed. Identify the existing fictional catalog at `config/merchant_catalog.json` as evaluation data on camera. Publication is **OPERATOR-ONLY**. [Demo](assets/DEMO.mp4) · [Asset index](ASSETS.md)

## Start the demo

From the repository root, activate the project venv. In a fresh Bash subshell, load the authorized CMC and model credentials via your secret manager or the hidden prompts below. The demo binds to loopback and uses a fresh SQLite database. The Python setup registers the shop and advisor routes in this local process with both commerce feature gates off.

```bash
export PYTHON_DOTENV_DISABLED=1 DEMO_MODE=true ENABLE_CMC=true
export ENABLE_MERCHANT_CHECKOUT=false ENABLE_EXTERNAL_AFFILIATE=false
export ENABLE_TELEGRAPH=false ENABLE_QDAY_TESTNET_CHECKOUT=false
export ENABLE_TENANT_PAYPAL_SANDBOX=false FLAGSMITH_EXPERIMENT_ENABLED=false
export ENABLE_PLATFORM=false ENABLE_SHOPPER_ACCOUNTS=false ENABLE_MERCHANT_ACCOUNTS=false
export ENABLE_REACTIVE_WORKSPACE=false ENABLE_AMAZON_CREATORS=false
export PREFERRED_URL_SCHEME=http APP_BASE_URL=http://127.0.0.1:5089
export DATABASE_URL='' DASHBOARD_TOKEN='' FLASK_SECRET_KEY=''
export PAYPAL_CLIENT_ID='' PAYPAL_CLIENT_SECRET='' PAYPAL_WEBHOOK_ID=''
export COMMERCE_DATABASE_URL="sqlite:///$(mktemp -d)/demo.db"
export AI_PROVIDER=featherless OPENAI_API_KEY='' AI_MAX_RETRIES=0
read -rsp 'Campaign CMC key: ' CMC_API_KEY; printf '\n'; export CMC_API_KEY
read -rsp 'Authorized Featherless key: ' FEATHERLESS_API_KEY; printf '\n'; export FEATHERLESS_API_KEY
python - <<'PY'
from config import Config
from web.commerce_routes import create_commerce_blueprint
from web_dashboard_clean import create_app

config = Config()
app = create_app(config)
app.register_blueprint(create_commerce_blueprint(config))
app.run(host='127.0.0.1', port=5089, debug=False, use_reloader=False)
PY
```

An authorized OpenAI setup uses `AI_PROVIDER=openai` and `OPENAI_API_KEY` with `FEATHERLESS_API_KEY` empty. For a credential-free rehearsal, run the judge replay and describe the model double in the recording. [Judge replay](JUDGE_GUIDE.md)

## Suggested recording under two minutes

| Time | Show and say |
| --- | --- |
| 0:00–0:20 | Open `/merchant/market-references?symbol=BTC`. Show the attributed USD reference and source time. Explain that this is search context and the shop reads merchant prices. |
| 0:20–0:50 | In `/shop#assistant`, leave the optional numeric budget blank. Ask `desk organizer under 0.0006 BTC`. Adjust the asset amount if the live reference moved so the search cap falls between the demo tray’s USD 18.50 and stand’s USD 32.00. |
| 0:50–1:15 | Point to the catalog-priced result and the source notice. In the browser network response show `cart_proposal` containing SKU and quantity and compare its displayed total with the selected catalog prices. Skip the cart if the model proposes none. |
| 1:15–1:40 | Show the sanitized live browser evidence and endpoint in code. The archived result used real CMC and Featherless responses. Describe the model mode of the new recording separately. |
| 1:40–1:55 | Show the pre-round client commit and identify the new model path. If useful, show a pre-rehearsed request after restarting with `ENABLE_CMC=false` and point to the notice that the asset budget was skipped. |

Keep `.env`, terminal history, request headers, and provider consoles out of the recording. End the loopback process after rehearsal.
