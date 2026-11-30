"""Read an Anjoman job's provider-reported state; never submit or cancel jobs.

The authenticated API report is not an independently verified settlement proof.
"""
from dataclasses import dataclass, field
from decimal import Decimal, DecimalException
import time
from uuid import UUID

import requests

from .client import decode_provider_json
from .credentials import credential_id, normalize_api_key
from .errors import InvalidResponse

_JOBS_URL = 'https://backend.telegraphprotocol.com/agent/jobs/'
_MAX_BYTES = 65536


class JobLookupError(Exception):
    """A job could not be safely retrieved."""


@dataclass(frozen=True)
class JobReport:
    job_id: str
    status: str
    cost_usd: Decimal | None
    # Untrusted private provider content: no HTML rendering, logging, URL fetching,
    # financial interpretation or independent provenance/settlement claim.
    answer: str | None = field(default=None, repr=False)
    source_count: int = 0
    raw_response: bytes = field(default=b'', repr=False)


def _cost(value):
    if isinstance(value, bool) or not isinstance(value, (str, int, Decimal)):
        raise ValueError('Invalid reported cost')
    if isinstance(value, str) and len(value) > 128:
        raise ValueError('Reported cost representation too long')
    number = Decimal(value)
    if (not number.is_finite() or number < 0 or len(number.as_tuple().digits) > 32
            or number.as_tuple().exponent < -18 or number.adjusted() > 9):
        raise ValueError('Reported cost outside capture limits')
    # Deliberately do not clamp to the reservation: an overcharge assertion must
    # remain visible for review, without releasing a hold or marking it settled.
    return number


class AnjomanJobClient:
    """GET a single account-scoped job with a fixed origin and no redirects."""

    def __init__(self, api_key, *, request=None):
        try:
            self._key = normalize_api_key(api_key)
        except ValueError:
            raise JobLookupError('Anjoman API key is not configured correctly') from None
        self._credential_id = credential_id(self._key)
        self._request = request or requests.get

    def get_job_for_attempt(self, ledger, attempt_id, *, actor, merchant):
        """Read only the locally correlated job using the originally bound key.

        Expiry/revocation blocks new spending, not reconciliation reads. Key
        rotation is not an automatic account relink. No ledger state is changed.
        """
        job_id = ledger.lookup_job(attempt_id, actor=actor, merchant=merchant,
                                   credential_id=self._credential_id)
        return self.get_job(job_id)

    def get_job(self, job_id):
        try:
            if not isinstance(job_id, str) or str(UUID(job_id)) != job_id:
                raise ValueError('Invalid job ID')
        except (ValueError, AttributeError):
            raise JobLookupError('Job ID must be a canonical UUID') from None
        deadline = time.monotonic() + 10
        try:
            response = self._request(
                _JOBS_URL + job_id,
                headers={'Authorization': 'Bearer ' + self._key, 'Accept': 'application/json'},
                timeout=10, allow_redirects=False, stream=True,
            )
            try:
                if response.status_code != 200:
                    raise JobLookupError('Anjoman job lookup failed')
                parts, size = [], 0
                for part in response.iter_content(chunk_size=8192):
                    if time.monotonic() >= deadline:
                        raise JobLookupError('Anjoman job lookup deadline exceeded')
                    size += len(part)
                    if size > _MAX_BYTES:
                        raise JobLookupError('Anjoman job response is too large')
                    parts.append(part)
                if time.monotonic() >= deadline:
                    raise JobLookupError('Anjoman job lookup deadline exceeded')
                raw = b''.join(parts)
            finally:
                response.close()
        except JobLookupError:
            raise
        except Exception:
            raise JobLookupError('Anjoman job service unavailable') from None
        try:
            body = decode_provider_json(raw)
            pending = [(body, 0)]
            while pending:
                value, depth = pending.pop()
                if isinstance(value, (dict, list)):
                    if depth >= 32:
                        raise ValueError('Job response nesting exceeds capture limits')
                    children = value.values() if isinstance(value, dict) else value
                    pending.extend((child, depth + 1) for child in children)
            if not isinstance(body, dict):
                raise ValueError('Invalid response')
            status = body['status']
            if (not isinstance(status, str) or not status.isascii()
                    or not status.isidentifier() or len(status) > 40):
                raise ValueError('Invalid job status')
            cost = body['costUsd']
            if 'jobId' in body and body['jobId'] != job_id:
                raise ValueError('Mismatched job identifier')
            answer = body.get('answer')
            if answer is not None and (not isinstance(answer, str)
                                       or len(answer.encode('utf-8')) > 16384):
                raise ValueError('Invalid answer')
            sources = body.get('sources', [])
            if not isinstance(sources, list) or len(sources) > 32:
                raise ValueError('Invalid source list')
            # The official docs do not specify a source-item schema. Preserve the
            # bounded original JSON; never invent provider IDs or receipt fields.
            return JobReport(job_id, status, None if cost is None else _cost(cost),
                             answer, len(sources), raw)
        except (ValueError, TypeError, KeyError, UnicodeError, DecimalException, InvalidResponse):
            raise JobLookupError('Anjoman job response is invalid') from None
