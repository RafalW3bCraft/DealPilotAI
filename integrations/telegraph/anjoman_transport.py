"""Experimental escrow transport; not enabled or wired to application routes.

An injected POST callable is mandatory. Its caller must establish trusted buyer
authorization, account/key identity, testnet binding and independent review
before enabling any real transport. A provider response is not settlement proof.
"""
import json
from dataclasses import dataclass
from uuid import UUID

from .anjoman_balance import _unique_pairs
from .credentials import credential_id, normalize_api_key

_URL = 'https://backend.telegraphprotocol.com/agent/chat'
_MAX_BYTES = 65536


class TransportError(Exception):
    """An ambiguous or invalid provider result needs manual reconciliation."""


@dataclass(frozen=True)
class SubmittedJob:
    job_id: str


class AnjomanTransport:
    def __init__(self, api_key, ledger, *, request=None):
        try:
            self._key = normalize_api_key(api_key)
        except ValueError:
            raise TransportError('Invalid Anjoman API key configuration') from None
        if not callable(request):
            raise TransportError('No transport is configured; paid execution is disabled')
        self._credential_id = credential_id(self._key)
        self._ledger = ledger
        self._request = request

    def dispatch(self, attempt_id, *, actor, merchant, symbol, amount):
        payload = self._ledger.begin_dispatch(attempt_id, actor=actor, merchant=merchant,
                                              symbol=symbol, amount=amount,
                                              credential_id=self._credential_id)
        return self._submit(attempt_id, actor=actor, merchant=merchant, payload=payload)

    def dispatch_shipping(self, attempt_id, *, actor, merchant, origin, destination, weight_kg, amount):
        payload = self._ledger.begin_shipping_dispatch(
            attempt_id, actor=actor, merchant=merchant, origin=origin, destination=destination,
            weight_kg=weight_kg, amount=amount, credential_id=self._credential_id)
        return self._submit(attempt_id, actor=actor, merchant=merchant, payload=payload)

    def _submit(self, attempt_id, *, actor, merchant, payload):
        job_id = None
        try:
            response = self._request(
                _URL, json=payload,
                headers={'Authorization': 'Bearer ' + self._key, 'Accept': 'application/json'},
                timeout=(10, 100), allow_redirects=False, stream=True,
            )
            try:
                if response.status_code not in (200, 202):
                    raise TransportError('Provider response requires review')
                chunks, total = [], 0
                for chunk in response.iter_content(chunk_size=8192):
                    total += len(chunk)
                    if total > _MAX_BYTES:
                        raise TransportError('Provider response requires review')
                    chunks.append(chunk)
                body = json.loads(b''.join(chunks), object_pairs_hook=_unique_pairs)
                candidate = body['jobId']
                if not isinstance(candidate, str) or str(UUID(candidate)) != candidate:
                    raise ValueError('invalid job identifier')
                job_id = candidate
            finally:
                response.close()
        except Exception:
            # Even a timeout or HTTP error can represent an accepted, chargeable job.
            try:
                self._ledger.require_review(attempt_id, actor=actor, merchant=merchant)
            except Exception:
                pass  # The durable dispatching state still prevents a retry.
            raise TransportError('Provider result unknown; do not retry, reconcile manually') from None
        try:
            self._ledger.require_review(attempt_id, actor=actor, merchant=merchant, job_id=job_id)
        except Exception:
            raise TransportError('Job persistence failed; do not retry, reconcile manually') from None
        return SubmittedJob(job_id)
