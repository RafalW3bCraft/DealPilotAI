# Project ECC adapter

Reference: Everything Claude Code, inspected commit `90606c8315ee09cafc303515c5f33024db6b9882`.
The project-local Cursor adapter was installed by the upstream managed installer:

```sh
node /path/to/ecc/scripts/install-apply.js --target cursor \
  --skills verification-loop,security-review,production-audit --no-hooks --json
```

Run from the repository root. Checkout the full reference SHA first; install its
lockfile dependencies with `npm ci --ignore-scripts --no-audit --no-fund`.
The first attempt failed because `sql.js` was missing. A separate temporary
checkout with those pinned dependencies completed the managed installation.
`.cursor/ecc-install-state.json` contains the managed inventory and hashes.
Upstream bundles transitive rules and skills with these selections.

Applied guidance: `.cursor/skills/verification-loop/SKILL.md`,
`.cursor/skills/security-review/SKILL.md`, and
`.cursor/skills/production-audit/SKILL.md`.

Automatic hooks were explicitly excluded. Cursor was not launched, the bundled
Chrome DevTools MCP server was not invoked, and no Codex-native ECC hooks ran.
Compilation, Ruff, pytest, browser, database, dependency and secret checks are
manual commands recorded separately. An installed adapter is not proof that a
hook or independent review ran.

After Git metadata loss, the project was reconstructed in the `recovered` worktree.
The old install-state target referred to the original checkout. Its state was saved
outside the repository and the pinned managed installer was rerun for the recovered
worktree. The regenerated state points at this worktree; automatic hooks remain
disabled. No hook or bundled MCP server was executed.

## Codex check — 2026-11-21

The recovered worktree has the existing managed Cursor adapter described above;
no project-local Codex ECC installation was found. The [current upstream README](https://github.com/affaan-m/ECC)
describes native plugin and project-local approaches as distinct paths. No Codex
plugin, global sync, hooks, or additional adapter was installed or invoked in this
checkpoint. Existing local ECC guidance was read manually; this is not a claim of
native Codex skill or hook execution.
