# Terminal 3 boundary and private procurement component

`policy.py` is independent local commercial policy. `sdk_boundary.mjs` calls the
actual pinned stateless SDK0.8.0 for bounded discovery. Its default operator CLI
uses full SDK5.44.1 TLS attestation and a bounded credential-free manifest worker;
raw global fetch and browser fallback are refused. Both SDK versions resolve
consistently through the lockfile. No execution, delegation or funding is enabled.

`procurement-vault/` is an Apache-2.0 Rust/WASI component: a buyer stores a
fixed-quote private budget policy, and the pinned delegated agent receives only
an eligibility boolean and commitment. Native/SDK/PostgreSQL tests use synthetic
identity, host, catalog and response inputs. The component is not deployed.
The current official endpoint still rejects TLS attestation; no actual protected
workflow or adoption has been verified. No payment or stock authority is granted.

See [protected workflow, build, reuse, security and activation gates](../../docs/hackathon-mania/TERMINAL3_PROTECTED_PROCUREMENT.md)
and [existing organization/agent setup](../../docs/hackathon-mania/TERMINAL3_SDK_READS.md).
