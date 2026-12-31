# Procurement boundary review

| Boundary | Enforcement | Check |
|---|---|---|
| Request and catalog | Validate finite budget, limit rows and treat descriptions as data. Only the registered lookup records approved observations. | [Advisor cases](../../../../tests/commerce/test_cortensor.py) |
| Model output | Require exact object fields, bounded text, known identifier, budget, trace and completion. Recheck terms before quote. | [Selection cases](../../../../tests/commerce/test_cortensor_output.py) |
| Inference | Explicit local port or hosted opt-in. Isolated process, random guard credential, fixed destinations, no proxy inheritance or redirects. Reject unknown model aliases and interrupted runs. | [Transport checks](../../../../tests/security/test_cortensor_smoke_guard.py) |
| Evidence | Private child result file, allowlisted diagnostics and count of actual responses. Missing current CPU record or modified artifact fails verification. | [Package checks](../../../../tests/security/test_cortensor_package.py) |

A local operator controls the model server and can choose its alias. Verify the weight checksum separately. The manifest measures file consistency, not signer identity. Do not rely on model text as authorization or reuse a test quote for checkout. The [resource-warning reproduction](BUILDING_BLOCKS_AND_LEARNINGS.md#reproducible-resource-warning-for-sdk-maintainers) remains relevant to long-running deployments.
