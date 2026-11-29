# Isolated local Flagsmith

Status: **local setup verified complete** on 2026-11-29 UTC.
[Sanitized evidence](setup-evidence.json) records source hashes, pinned images,
checks and earlier failures. This evaluation instance is separate from the hosted
DealPilotAI application. No public deployment was activated. The later approved local Development
experiment is now running; see the Track01 evidence linked below.

## Access

- Dashboard: http://localhost:8000
- Local administrator: `admin@example.com` (Admin User).
- Generated password, environment keys and full commands: ignored
  [private handoff](private/HANDOFF.md), mode `0600`.
- Organization: **DealPilotAI**.
- Project: **DealPilotAI Toggle Wars**.
- Environments: **Development** and **Production**; both are local environments.
- SDK API: `http://localhost:8000/api/v1/`.
- SDK events: `http://localhost:8000/api/`.

The instance reports no email provider. The bootstrap administrator can sign in
with its generated password; email delivery/recovery is not configured here.
Never paste or commit private file contents.

## Verified checks

- Rootless Podman 5.4.2 with Docker Compose 2.26.1.
- Project `dealpilot-flagsmith`; official upstream Compose revision
  `fe9b4cd9a1e28fea0cc18af4331f35f02bf12823` and SHA recorded.
- Resolved Flagsmith/PostgreSQL image digests pinned in the isolated `.env`.
- Ports exclusively `127.0.0.1:8000` and `127.0.0.1:8001`; PostgreSQL has no
  published port. The wrapper explicitly selects local config/environment.
- Migration exited 0; PostgreSQL healthy; app and processor running.
- Dashboard HTML and both liveness endpoints return HTTP 200.
- Experimentation enabled; expected administrator identity/privilege verified.
- Both environments have a retrieved `connected` PostgreSQL warehouse with exact
  source `flagsmith_database`.
- Official CLI v2.0.0 installed after release checksum verification; no shell
  startup files changed.
- CLI auth reports a master key from `$FLAGSMITH_API_KEY_localhost_8000`;
  project listing returns the expected project. Exactly one named CLI key exists
  and it is an organization administrator key.
- Seventeen synthetic bootstrap regressions pass; compilation, Ruff and diff
  checks pass. Independent reviews repaired and checked recovery/security cases.

The built-in warehouse is for evaluation. Full application tests and unrelated
SDK/UI drafts were not revalidated by this local setup checkpoint.

## Use the CLI

From the DealPilotAI root:

```sh
source flagsmith/flagsmith.env
~/.local/bin/flagsmith auth status
~/.local/bin/flagsmith project list
```

Both the export file and private handoff are ignored and mode `0600`. The entire
`flagsmith/` tree is excluded from application Docker images. Commerce `.env`
and hosted payment settings are unchanged.

## Recovery history

The initial image pull failed because the Podman API socket was inactive. After
owner-authorized resume the socket was already active, and the pull passed.
A subsequent CLI export failed because `Path.open` does not accept `opener`.
The corrected `cli-export` stage used the already-saved key; it created no new
key. Exclusive mode-0600 writing, quote handling, organization matching and
symlink/overwrite refusal have regression tests. Earlier errors remain in evidence.

Preserve `.env`, `flagsmith.env`, private credentials and database volumes.
Bootstrap stages are operator tools, not commands to rerun indiscriminately.
If credentials or users already exist unexpectedly, stop for inspection; never
reset the database or create duplicate keys to recover.

## Teardown reference

These commands select only this new Compose project; neither was executed.
Stop while preserving the database:

```sh
./flagsmith/compose down
```

Delete the stack and its database volume (**destructive**):

```sh
./flagsmith/compose down -v
```

## Verified experiment checkpoint

The operator approved the local Development experiment. Official Python SDK6.3.0
now drives one running keyed multivariate experiment, browser-render exposures
and persisted quote conversions. The actual warehouse/results snapshot contains
205 exposures and102 conversions, using explicitly synthetic traffic; this is not
human adoption or a demonstrated winning variant. Both local environments still
have connected evaluation warehouses; the experiment runs only in Development.

[Track01 package, reproducible setup, results and actual recording](../docs/hackathon-mania/submissions/flagsmith/README.md).
Source implementation:72884d2; later helper reporting fix is documented in the
package. Registration/form access was operator-confirmed. Public candidate CI,
source/video publication approval and actual submission remain independent gates.
No hosted financial control or production setting was changed.
