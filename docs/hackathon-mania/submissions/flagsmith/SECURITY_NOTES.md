# Scope and security

Presentation only: same catalog, totals, stock checks, quotes, CSRF, permissions
and financial controls in both variants. No live payment/wallet changes.

Experiment identifiers are HMAC pseudonyms, namespaced by endpoint/environment.
No email, Firebase UID, raw actor ID, prompt, price, cart or order identifier is
sent as an event trait. Opaque exposure tokens are actor-bound and never rendered
in HTML; exposure and conversion deduplicate in persistent storage.

Claims persist before dispatch. Crashes and ambiguous failures stay held without
replay; missing events are reported honestly. The10-minute eligibility window is
a bounded session definition, not a count of unique people. Native event payloads
cannot atomically carry the experimentID, so freeze provider configuration and
identity secret throughout evaluation.

SDK requests refuse redirects, ambient proxies/netrc and non2xx responses.
Paired custom endpoint config requires HTTPS except literal loopback HTTP. Local
administrator keys stay in ignored mode0600 files and never reach browser code.
Amount magnitude/precision bounds prevent Decimal formatting amplification.

This is not an Internet-facing Flagsmith deployment: no mail provider, hosted
connectivity, backup/recovery drill or production operational signoff is claimed.
CloudRun cannot reach a workstation's loopback; production needs an approved
reachable secured service. Disabling the optional feature retains control.
