# Component review before deployment

Use Rust 1.91.1, the reviewed Cargo.lock and a new empty target directory. Follow the [build and capability commands](../../TERMINAL3_PROTECTED_PROCUREMENT.md#build-and-reproduce-locally). If setting `CARGO_TARGET_DIR`, substitute that directory for `target` in the validation commands. Compare both the Wasm and decoded WIT digests against [15 December evidence](../../evidence/terminal3_candidate_2026-12-15.json). The cached November binary has an identical interface but different bytes.

Before deployment, an authorized operator must confirm the Testnet tenant and subject, an attested transport, stable contract identifier, exact capability list, private map ownership, restrictive ACLs, deletion policy, rollback version and credit ceiling. Review every mismatch, even if the WIT matches. Do not install an unverified component.

After an approved deployment, independently read back its identifier, version and manifest. Test narrow delegation, denial, withdrawal and recovery with consented data. Retain sanitized references only. Disable new checks on any trust-anchor or version mismatch. No component deployment or provider grant is recorded here.
