#!/usr/bin/env bash
# Build the reviewed component locally. No provider calls, migration or deployment.
set -euo pipefail
cd "$(dirname "$0")/../integrations/terminal3/procurement-vault"
# Avoid embedding local usernames and registry paths in the release bytes.
cargo_home=$(cd "${CARGO_HOME:-$HOME/.cargo}" && pwd -P)
export CARGO_HOME="$cargo_home"
export CARGO_ENCODED_RUSTFLAGS="--remap-path-prefix=$cargo_home=/cargo"$'\x1f'"--remap-path-prefix=$(pwd -P)=/component"
cargo build --locked --release --target wasm32-wasip2
component="${CARGO_TARGET_DIR:-target}/wasm32-wasip2/release/dealpilot_procurement_vault.wasm"
if LC_ALL=C grep -Faql -e "$cargo_home" -e "$(pwd -P)" "$component"; then
  echo "Refusing a component containing local build paths" >&2
  exit 1
fi
sha256sum "$component"
