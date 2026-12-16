# MetaMask deploy — NEXT manual action for Art

**Status:** Merchant recipient is set. **Next gate = your explicit spend/sign to deploy the router.**
This file does not broadcast, hold keys, or enable public QDay checkout.

| Pin | Value |
|---|---|
| Contract | `QDayInvoicePayments` (`integrations/aevum/contracts/QDayInvoicePayments.sol`) |
| Chain | Aevum Testnet **44005** |
| RPC | `https://rpc-test.qday.info` |
| Explorer | `https://explorer-test.qday.info` |
| Expected runtime SHA256 | `d3bcfebeeb9925c263cb4b24da742513113bc0caa10e3cfe84c92599a5efa864` |
| Gas limit (recommended) | **762884** (~**0.00076 tQDAY** at 1 gwei; abort if ≫ 0.05 tQDAY) |
| Constructor args | **none** |
| Merchant recipient (NOT the router) | `0xacA92E438df0B2401fF60dA7E4337B687a2435DA` |
| Buyer (NOT the recipient) | `0x8C885F09623149d94771F79a9bc3E316a8b5889C` |

Prefer a deployer EOA ≠ merchant recipient. Buyer may deploy if it has tQDAY.

## Do this once you approve the testnet spend

1. MetaMask → network **44005** / RPC above / currency `tQDAY`.
2. (Optional) regenerate artifact:
   ```bash
   npm --prefix integrations/aevum ci --ignore-scripts
   node scripts/plan_qday_deploy.cjs > /tmp/qday-unsigned-deploy-plan.json
   ```
   Confirm `broadcast: false` and runtime SHA256 matches the pin above.
3. Review **creation bytecode** from
   `integrations/aevum/artifacts/QDayInvoicePayments.json`, field `bytecode`.
   Use an operator-controlled deployment tool with an explicit contract-creation
   transaction. Contract creation has **no recipient/to address**, zero native
   value and the exact creation bytecode as data. Do not paste bytecode into a
   normal payment/recipient form. No specific Remix bytecode button or completed
   wallet interaction has been verified by this guide. If your tool cannot show
   the exact creation request, stop and prepare a reviewed tool-specific flow.
4. The local estimated gas limit is **762884** at an assumed 1 gwei. Recheck actual
   network fees, review the resulting full limit/cost against the **0.05 tQDAY**
   ceiling, and stop if it cannot be bounded. Sign only after separate approval.
5. Wait for mining on `https://explorer-test.qday.info`.

## Report back (public / nonsecret only)

1. Deploy **transaction hash**
2. Deployed **router contract address**
3. **Block** number
4. **Deployer** public address
5. Optional: explorer shows contract code at that address

Do **not** send private keys, seeds, passwords, or cookies.

## After your report (engineering; checkout stays off)

Independent `eth_getCode` + runtime hash check → fill
`ROUTER_CONTRACT_ADDRESS_AFTER_DEPLOY` → assemble activation manifest for a
**separate** activation approval. Never use the merchant recipient as the router.
