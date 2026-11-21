"""Read-only job lookup tests use simulated provider responses."""
from decimal import Decimal
from unittest.mock import Mock

import pytest
import requests

from integrations.telegraph.anjoman_jobs import AnjomanJobClient, JobLookupError

JOB = '2f9a0000-0000-4000-8000-000000000001'


def reply(status=200, body=b'{"status":"complete","costUsd":0.01}'):
    result = Mock(status_code=status)
    result.iter_content.return_value = iter([body])
    return result


def test_report_is_provider_claim_and_does_not_expose_key():
    request = Mock(return_value=reply())
    report = AnjomanJobClient('secret', request=request).get_job(JOB)
    assert (report.job_id, report.status, report.cost_usd) == (JOB, 'complete', Decimal('0.01'))
    assert 'secret' not in repr(report)
    args, options = request.call_args
    assert args == ('https://backend.telegraphprotocol.com/agent/jobs/' + JOB,)
    assert options['allow_redirects'] is False
    assert options['stream'] is True


def test_pending_cost_can_be_null():
    request = Mock(return_value=reply(body=b'{"status":"running","costUsd":null}'))
    assert AnjomanJobClient('secret', request=request).get_job(JOB).cost_usd is None


@pytest.mark.parametrize('job', ['../spend', 'https://evil.test', '', JOB.upper(), None])
def test_bad_job_ids_do_not_call_transport(job):
    request = Mock()
    with pytest.raises(JobLookupError):
        AnjomanJobClient('secret', request=request).get_job(job)
    request.assert_not_called()


@pytest.mark.parametrize('body', [b'{}', b'not json', b'{"status":"complete","costUsd":-1}',
    b'{"status":"complete","costUsd":true}', b'{"status":"complete","status":"failed","costUsd":0}',
    b'{"status":"complete","costUsd":"NaN"}', b'x' * 65537])
def test_invalid_responses_are_rejected(body):
    response = reply(body=body)
    with pytest.raises(JobLookupError):
        AnjomanJobClient('secret', request=Mock(return_value=response)).get_job(JOB)
    response.close.assert_called_once()


@pytest.mark.parametrize('status', [301, 401, 404, 429, 500])
def test_http_failure_is_redacted(status):
    response = reply(status=status, body=b'secret')
    with pytest.raises(JobLookupError) as error:
        AnjomanJobClient('secret', request=Mock(return_value=response)).get_job(JOB)
    assert 'secret' not in str(error.value)
    response.close.assert_called_once()


def test_transport_failure_is_redacted():
    with pytest.raises(JobLookupError) as error:
        AnjomanJobClient('secret', request=Mock(side_effect=requests.RequestException('secret'))).get_job(JOB)
    assert 'secret' not in str(error.value)
