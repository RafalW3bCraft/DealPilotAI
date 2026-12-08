# Read-only Telegraph job recovery

This is an internal recovery primitive, not a public paid workflow or settlement
verifier. No new provider request was executed during its implementation.

## Supported contract

The current [official API-key documentation](https://anjoman.ai/docs/using/api-keys)
says a finished `GET /agent/jobs/{jobId}` carries its written answer and cost.
Source-item fields are unspecified. The client preserves original bounded JSON
bytes; it does not invent a provider identifier, shipping quote or receipt format.
The documented job response can omit an answer while running, so output is optional.

`AnjomanJobClient.get_job_for_attempt(ledger, attempt_id, actor=..., merchant=...)`
first resolves the job through the configured canonical ledger. Actor and merchant
must be derived from authenticated server authorization. The original grant's
normalized credential fingerprint must match the actual key configured in the
client. A rotated key is not automatically linked to the same account. Legacy
unbound credentials, another owner/tenant, undispatched attempts and missing job
IDs are rejected before HTTP. A canonical UUID check prevents endpoint substitution.

An expired/revoked spending grant still permits this restricted read of an already
correlated job. It cannot authorize another POST, cancel a dispatched reservation,
release held funds, publish products or change settlement. SQLite and PostgreSQL
reuse the same read-only policy; no migration or new SQL statement is introduced.

## Response and privacy limits

- Fixed official HTTPS origin, no redirect or retry; status must be200. Responses
  close even on errors.64KiB maximum decoded stream size. A10-second elapsed check
  runs between chunks and after the final chunk; one active socket read can still
  consume its configured10-second timeout, so this is not a hard wall-clock kill.
- Strict UTF8, duplicate-key/nonfinite/Decimal-error rejection; explicit maximum32
  nested containers works independently of native Python parser depth behavior.
- Optional answer is at most16KiB UTF8; at most32 opaque source items. Their shape
  is not asserted, rendered or fetched. Source references are provider claims.
- Cost is a finite nonnegative bounded Decimal, maximum32 significant digits,
  fractional exponent no lower than−18 and adjusted exponent no greater than9.
  Limits protect capture, not financial authority. An assertion above the held
  cap is retained for review rather than silently clamped or accepted as paid.
- `JobReport.answer` and `raw_response` are excluded from its representation.
  They remain private untrusted data; do not pass the dataclass to `asdict`, logs,
  public JSON, model tools or HTML. Any future UI requires deliberate authorized
  projection and escaping. Errors omit response content and credentials.

## Verification and unfinished work

The focused parser/ledger/transport/credential suites use synthetic HTTP. Actual
isolated PostgreSQL exercises persistence/restart, expired/revoked grants and
cross-owner/key denial without changing held amounts or attempt state. See
[recorded evidence](evidence/telegraph_job_recovery_2026-11-30.json).

The original job ID/request correlation is durable. **The full answer is not yet
persisted by this increment**; a later provider read can change or become
unavailable. No evidence of actual provider answer recovery is claimed by mocks.
A separately reviewed versioned shared-store result-capture migration, canonical
legacy-hold cutover, bounded paid dispatch, independent proof verification,
meaningful downstream task and authorized genuine execution remain necessary.
The dispatch parser is unchanged to avoid losing a known job ID because an
optional answer was malformed. Receipt trust and payer binding are separate
[provider prerequisites](evidence/telegraph_trust_recheck_2026-11-30.json).
