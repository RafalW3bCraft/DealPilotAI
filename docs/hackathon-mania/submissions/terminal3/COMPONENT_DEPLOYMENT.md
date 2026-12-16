# Component review before deployment

Use Rust 1.91.1, the reviewed Cargo.lock and a new empty target directory. Follow the [build and capability commands](../../TERMINAL3_PROTECTED_PROCUREMENT.md#build-and-reproduce-locally). If setting `CARGO_TARGET_DIR`, substitute that directory for `target` in the validation commands. Compare both the Wasm and decoded WIT digests against [16 December evidence](../../evidence/terminal3_candidate_2026-12-16.json). The cached November binary has an identical interface but different bytes.

Before deployment, an authorized operator must confirm the Testnet tenant and subject, an attested transport, stable contract identifier, exact capability list, private map ownership, restrictive ACLs, deletion policy, rollback version and credit ceiling. Review every mismatch, even if the WIT matches. Do not install an unverified component.

After an approved deployment, independently read back its identifier, version and manifest. Test narrow delegation, denial, withdrawal and recovery with consented data. Retain sanitized references only. Disable new checks on any trust-anchor or version mismatch. No component deployment or provider grant is recorded here.

The original build embedded local Cargo paths. A canonical rebuild reproduced the previous SHA-256 `26851536f3f1489f7d2d7d5a644361647b7daf49d576be492e05e6a3bbf6fea9`. The [release build](../../../../scripts/build_terminal3_component.sh) now remaps local paths. Two builds using separate Cargo homes produced the same new SHA-256 `d79e6355b7ee4afe8416a531565f1c57851b73d46cc90b3355fb852626db112c`. The decoded WIT SHA-256 remained `c3bc3410a3bc5fd219ce2473d101f4369fffb1046a6268c86289b3b61d4441ab`. Use the new digest only with this build procedure.
