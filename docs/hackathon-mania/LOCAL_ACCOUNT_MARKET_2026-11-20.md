# Local merchant account and market reference checkpoint

The optional individual-account sign-in at `/merchant/account/sign-in` can open
`/merchant/market-references`. It uses an account session and shows a current,
server-fetched CoinMarketCap USD reference with attribution, asset ID and update
time. References are not checkout rates. Anonymous requests and the legacy shared
merchant token do not grant access outside demo mode. The account login endpoint
has an in-process rate limit; a staging deployment additionally needs ingress
rate limiting, HTTPS and secure operational configuration.

For the recovered worktree, install the project's requirements in a virtualenv,
set a strong private `FLASK_SECRET_KEY` and `CMC_API_KEY` in its ignored `.env`,
set `DEMO_MODE=false`, `ENABLE_MERCHANT_ACCOUNTS=true` and `ENABLE_CMC=true`,
then run from the project directory:

```sh
python scripts/provision_merchant.py
python scripts/run_web.py --port 5000
```

The provisioning script prompts for an owner email, organization name and
password without putting the password on the command line. Save the printed
organization ID to sign in. The local Flask server listens only on loopback and
is for development, not a staging or production deployment. Provisioning an
owner is an intentional local administration action; no account or customer
is fabricated by the setup.

CoinMarketCap campaign qualification, account terms and submission requirements
are separate from successful API connectivity. The market panel is read-only.
The larger merchant application, PayPal flows and sponsor integrations still
have the blockers recorded in STATUS and VERIFICATION; they are not live-money
ready. The existing history contains a historical credential finding whose
rotation remains unverified. A key shared in chat should be rotated with the
provider and the replacement set only in the ignored `.env`, never `.env.example`.
