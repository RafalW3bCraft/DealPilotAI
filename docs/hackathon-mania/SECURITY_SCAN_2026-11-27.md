# Secret scan and reviewed historical matches — 2026-11-27

The pinned [official Gitleaks 8.30.1 release](https://github.com/gitleaks/gitleaks/releases/tag/v8.30.1)
was downloaded from its release assets and checked against the release
SHA-256 checksum file before execution. Archive SHA-256:
`551f6fc83ea457d62a0d98237cbad105af8d557003051f41f3e7ca7b3f2470eb`.
The scanner runs locally; repository data was not uploaded to an audit service.

The initial all-available-Git-ref scan returned 17 potential matches (exit 2).
Each source location was inspected without printing or authenticating credentials:

| Count | Reviewed source context | Finding disposition |
|---|---|---|
| 1 | Support-route test request_key | Non-secret idempotency input, not an authentication credential |
| 2 | Merchant test-account PASSWORD constants | Synthetic accounts in disposable test databases |
| 10 | Historical test-command documentation | Provider-key assignments are empty; the generic detector spans into following shell commands |
| 2 | source_manifest in local_verification.json | Source-file SHA-256 checksums indexed by filenames |
| 2 | Vendored Semgrep secret-detector definitions | Private-key/webhook matching patterns, not configured credentials |

`.gitleaksignore` records only those exact commit/file/rule/line fingerprints,
with reasons. No file, directory, rule or future commit is globally excluded.
No source evidence was deleted or historical commits rewritten. A second scan
returned exit 0 with zero unreviewed findings. A new generated synthetic token
on stdin still caused exit 2, verifying detection remains active. This test
value was not a real credential and was not recorded in the evidence.

```bash
gitleaks git --log-opts=--all --redact=100 --ignore-gitleaks-allow \
  --no-banner --no-color --exit-code 2 --report-format json \
  --report-path /tmp/dealpilot-gitleaks-reviewed.json .
```

The raw redacted report remains private in /tmp. The committed
[evidence summary](evidence/secret_scan_2026-11-27.json) contains only detection
metadata, reviewed reasons and counts. CI checkout now requests full history;
actual remote CI remains pending.

This scan covers available refs, not missing or unreachable history, ignored
local secrets or external systems. It does not prove credential revocation.
The previously documented historical database-credential rotation confirmation
remains an independent release gate. No historical credential was printed or
used to authenticate. This is a source self-review, not an independent security
assessment or a production certification.
