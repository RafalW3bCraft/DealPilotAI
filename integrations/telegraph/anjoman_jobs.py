"""Read an Anjoman job's provider-reported state; never submit or cancel jobs.

The authenticated API report is not an independently verified settlement proof.
"""
import json
from dataclasses import dataclass
from decimal import Decimal
from uuid import UUID

import requests

from .anjoman_balance import _amount, _unique_pairs

_JOBS_URL = 'https://backend.telegraphprotocol.com/agent/jobs/'
_MAX_BYTES = 65536


class JobLookupError(Exception):
    """A job could not be safely retrieved."""


@dataclass(frozen=True)
class JobReport:
    job_id: str
    status: str
    cost_usd: Decimal | None


class AnjomanJobClient:
    """GET a single account-scoped job with a fixed origin and no redirects."""

    def __init__(self, api_key, *, request=None):
        if (not isinstance(api_key, str) or not api_key.strip()
                or any(c in api_key for c in '\r\n')):
            raise JobLookupError('Anjoman API key is not configured correctly')
        self._key = api_key.strip()
        self._request = request or requests.get

    def get_job(self, job_id):
        try:
            if not isinstance(job_id, str) or str(UUID(job_id)) != job_id:
                raise ValueError('Invalid job ID')
        except (ValueError, AttributeError):
            raise JobLookupError('Job ID must be a canonical UUID') from None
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
                    size += len(part)
                    if size > _MAX_BYTES:
                        raise JobLookupError('Anjoman job response is too large')
                    parts.append(part)
                raw = b''.join(parts)
            finally:
                response.close()
        except JobLookupError:
            raise
        except Exception:
            raise JobLookupError('Anjoman job service unavailable') from None
        try:
            body = json.loads(raw, parse_float=Decimal, object_pairs_hook=_unique_pairs)
            if not isinstance(body, dict):
                raise ValueError('Invalid response')
            status = body['status']
            if (not isinstance(status, str) or not status.isascii()
                    or not status.isidentifier() or len(status) > 40):
                raise ValueError('Invalid job status')
            cost = body['costUsd']
            return JobReport(job_id, status, None if cost is None else _amount(cost))
        except (ValueError, TypeError, KeyError, UnicodeDecodeError):
            raise JobLookupError('Anjoman job response is invalid') from None
