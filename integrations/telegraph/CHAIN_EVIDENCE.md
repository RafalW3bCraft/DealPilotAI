# Telegraph EVM chain evidence

`EvmTransferEvidence` is an opt-in, read-only component. Construct it with an
explicit callable `rpc(method, params)` that returns decoded JSON-RPC results,
then call `inspect` with the settlement and consumption records and the
preauthorized network, asset, payer, recipient, and integer amount. No RPC URL,
network activity, wallet, or payment signing is configured by this module.
The default confirmation policy is 12 blocks; this is a configurable confirmation
threshold, not a claim of protocol finality.

The adapter checks the testnet chain ID, successful receipt, canonical block
hash, confirmation count, and one exact ERC-20 transfer log. It returns the
transaction hash and log index for later durable allocation. It accepts the
provider's documented string representation of `amount_uusdc`. Two provider
receipt identities can refer to one transaction; neither a transaction hash nor
an independently checked transfer authenticates those identities. Receipt
identity is returned for correlation only.

**Do not connect this result to the purchasing settlement boundary.** It says
`chain_transfer_verified`, never `verified`; `consumption_verified` is always
false. The selected RPC provider is a trust assumption, and this component does
not independently verify Telegraph receipt authenticity, the request/response
binding, or exclusively allocate transfer logs to consumption records. A secure
provider authentication and durable allocation mechanism are required before
those claims can be treated as verified or spending enabled.

References: [Telegraph x402 documentation](https://anjoman.ai/docs/using/x402-inference)
and [Ethereum JSON-RPC](https://ethereum.org/en/developers/docs/apis/json-rpc/).
