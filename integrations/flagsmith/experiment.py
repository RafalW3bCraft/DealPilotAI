"""Presentation experiment using Flagsmith's optional, pinned Python SDK.

Evaluate before presentation; expose only after a recommendation is served.
The caller owns durable exposure/conversion deduplication and supplies an opaque
HMAC identity, never shopper IDs, prompts, cart contents, prices, or PII.
Submitting to the SDK is not proof of ingestion or warehouse attribution.
"""

from __future__ import annotations

import os
import re
import math
import threading
from ipaddress import ip_address
from dataclasses import dataclass
from importlib.metadata import version
from functools import wraps
from typing import Mapping
from urllib.parse import urlsplit

EXPERIMENT_FLAG = "dealpilot_recommendation_experience"
CONVERSION_EVENT = "cart_quote_created"
SDK_VERSION = "6.3.0"
VALUES = frozenset({"control", "transparent_budget"})
_OPAQUE_ID = re.compile(r"[a-f0-9]{64}\Z")
_EXPERIMENT_ID = re.compile(r"[A-Za-z0-9_-]{1,80}\Z")
_URL_PATH = re.compile(r"/(?:[A-Za-z0-9_-]+/)*[A-Za-z0-9_-]*\Z")
_TRANSPORT_LOCK = threading.Lock()


@dataclass(frozen=True)
class ExperimentDecision:
    value: str = "control"
    variant: str | None = None
    enrolled: bool = False
    source: str = "fallback"
    experiment_id: str | None = None


@dataclass(frozen=True)
class EventSubmission:
    """An SDK invocation, with no claim of remote delivery or attribution."""

    attempted: bool = False
    status: str = "not_submitted"


class FlagsmithExperiment:
    def __init__(self, client=None, *, configuration: str | None = None):
        self._client = client
        self.flag_name = EXPERIMENT_FLAG
        self._configuration = configuration or ("ready" if client is not None else "disabled")
        self._closed = False

    @classmethod
    def from_environment(cls, environ: Mapping[str, str] | None = None):
        env = os.environ if environ is None else environ
        key = env.get("FLAGSMITH_ENVIRONMENT_KEY", "").strip()
        enabled = env.get("FLAGSMITH_EXPERIMENT_ENABLED", "").strip().lower() == "true"
        if not enabled or not key:
            return cls()
        try:
            api_url, events_url = _configured_urls(env)
        except ValueError:
            return cls(configuration="invalid_config")
        try:
            client = _build_sdk_client(key, api_url=api_url, events_url=events_url)
        except Exception:
            # Credentials, SDK errors and response bodies must not enter logs.
            return cls(configuration="sdk_unavailable")
        return cls(client)

    def evaluate(self, identity: str) -> ExperimentDecision:
        if self._closed or self._client is None or not _valid_identity(identity):
            return ExperimentDecision()
        try:
            flag = self._client.get_identity_flags(identity).get_flag(self.flag_name)
            experiment = flag.experiment
            experiment_id = _normalised_experiment_id(getattr(experiment, "id", None))
            if (
                flag.enabled is not True
                or flag.value not in VALUES
                or experiment is None
                or experiment.in_experiment is not True
                or experiment_id is None
                or not isinstance(flag.variant, str)
                or flag.variant not in VALUES
            ):
                return ExperimentDecision()
            return ExperimentDecision(flag.value, flag.variant, True, "flagsmith", experiment_id)
        except Exception:
            return ExperimentDecision()

    def expose(self, identity: str, variant: str) -> EventSubmission:
        if (
            self._closed
            or self._client is None
            or not _valid_identity(identity)
            or not isinstance(variant, str)
            or variant not in VALUES
        ):
            return EventSubmission()
        try:
            self._client.track_exposure_event(self.flag_name, identifier=identity, value=variant)
        except Exception:
            return EventSubmission(True, "sdk_error")
        return EventSubmission(True, "submitted_to_sdk")

    def convert(self, identity: str) -> EventSubmission:
        if self._closed or self._client is None or not _valid_identity(identity):
            return EventSubmission()
        try:
            self._client.track_event(CONVERSION_EVENT, identifier=identity)
        except Exception:
            return EventSubmission(True, "sdk_error")
        return EventSubmission(True, "submitted_to_sdk")

    @property
    def diagnostics(self) -> dict:
        processor = getattr(self._client, "_event_processor", None)
        snapshot = processor.diagnostics() if hasattr(processor, "diagnostics") else {
            "failed_batches": 0, "pending_batches": 0,
        }
        return {**snapshot, "configuration": self._configuration, "closed": self._closed}

    def flush(self, timeout: float = 3.5) -> bool:
        """Wait at most five seconds for SDK HTTP attempts to settle.

        True means no pending request remains, including failed/dropped requests.
        It does not establish ingestion, warehouse storage or attribution.
        """
        processor = getattr(self._client, "_event_processor", None)
        if processor is None:
            return True
        try:
            return processor.wait(_bounded_timeout(timeout))
        except Exception:
            return False

    def close(self, timeout: float = 3.5) -> bool:
        """Stop accepting calls and finish the bounded wait; never replay events."""
        self._closed = True
        settled = self.flush(timeout)
        session = getattr(self._client, "session", None)
        if session is not None:
            session.close()
        # SDK events use a shared futures executor; never shut it down globally.
        return settled


def _valid_identity(identity: str) -> bool:
    return isinstance(identity, str) and _OPAQUE_ID.fullmatch(identity) is not None


def _normalised_experiment_id(value) -> str | None:
    if isinstance(value, bool) or not isinstance(value, (int, str)):
        return None
    if isinstance(value, int) and value <= 0:
        return None
    value = str(value)
    return value if _EXPERIMENT_ID.fullmatch(value) else None


def _bounded_timeout(value: float) -> float:
    value = float(value)
    if not math.isfinite(value):
        raise ValueError("Invalid wait timeout")
    return min(max(value, 0.0), 5.0)


def _configured_urls(environ: Mapping[str, str]) -> tuple[str | None, str | None]:
    api = environ.get("FLAGSMITH_API_URL", "").strip()
    events = environ.get("FLAGSMITH_EVENTS_API_URL", "").strip()
    # Never evaluate locally while accidentally sending events to Cloud.
    if bool(api) != bool(events):
        raise ValueError("Both Flagsmith URL overrides must be configured")
    if not api:
        return None, None
    return _validated_url(api), _validated_url(events)


def _validated_url(value: str) -> str:
    if any(char.isspace() or ord(char) < 32 for char in value) or "\\" in value:
        raise ValueError("Invalid Flagsmith URL")
    parsed = urlsplit(value)
    if (
        parsed.scheme not in {"http", "https"}
        or not parsed.hostname
        or parsed.username is not None
        or parsed.password is not None
        or parsed.query
        or parsed.fragment
        or "%" in parsed.netloc
        or (parsed.path and not _URL_PATH.fullmatch(parsed.path))
    ):
        raise ValueError("Invalid Flagsmith URL")
    # Validate the port eagerly: malformed input must never reach SDK transport.
    if parsed.port is not None and not 1 <= parsed.port <= 65535:
        raise ValueError("Invalid Flagsmith port")
    if parsed.scheme == "http":
        try:
            loopback = ip_address(parsed.hostname).is_loopback
        except ValueError:
            loopback = parsed.hostname == "localhost"
        if not loopback:
            raise ValueError("Flagsmith requires HTTPS outside loopback")
    return value.rstrip("/") + "/"


def _harden_sdk_transport(transport):
    """Keep SDK requests on the configured origin and ignore ambient credentials.

    The pinned SDK shares its event FuturesSession across clients. Harden that
    existing transport once, retaining its executor, native serialization and
    HTTP methods. This security policy applies to every SDK client sharing it.
    """
    from requests import HTTPError

    with _TRANSPORT_LOCK:
        if getattr(transport, "_dealpilot_single_origin", False):
            return
        original_request = transport.request

        @wraps(original_request)
        def single_origin_request(*args, **kwargs):
            kwargs["allow_redirects"] = False
            try:
                return original_request(*args, **kwargs)
            except RuntimeError:
                # The SDK silently swallows executor-shutdown RuntimeError.
                # Surface a generic dispatch failure so pending counts settle.
                raise HTTPError("Flagsmith request dispatch failed") from None

        def require_success(response, *args, **kwargs):
            if not 200 <= response.status_code < 300:
                # A 3xx is a failed attempt, including a redirect with valid JSON.
                raise HTTPError("Flagsmith request did not return success")
            return response

        transport.trust_env = False
        transport.proxies.clear()
        transport.request = single_origin_request
        transport.hooks["response"].append(require_success)
        transport._dealpilot_single_origin = True


def _build_sdk_client(environment_key: str, *, api_url: str | None = None, events_url: str | None = None):
    """Keep the SDK's evaluations, event serialization and futures transport.

6.3.0's default processor requeues failed batches and logs exception context.
The isolated subclass disables those retries/logs and its background timer;
max_buffer_items=1 still invokes the SDK's native flush per tracking call.
An outer flush wrapper counts pending batches for a bounded completion wait.
These private hooks are deliberately version-pinned and covered by wire tests.
"""
    if version("flagsmith") != SDK_VERSION:
        raise RuntimeError("Install the pinned Flagsmith optional requirements")

    from flagsmith import EventProcessorConfig, Flagsmith
    from flagsmith.analytics import EventProcessor
    from flagsmith.analytics import session as event_session
    from urllib3.util.retry import Retry

    class SingleAttemptProcessor(EventProcessor):
        def __init__(self, *args, **kwargs):
            super().__init__(*args, **kwargs)
            self.failed_batches = 0
            self.pending_batches = 0
            self._flush_lock = threading.Lock()
            self._completion = threading.Condition(self._lock)

        def start(self):
            # No timer, atexit retry, or pending event replay.
            pass

        def _handle_flush_result(self, future, events):
            failed = False
            try:
                future.result().raise_for_status()
            except Exception:
                # Failure is dropped; no sensitive exception/response logging.
                failed = True
            with self._completion:
                if failed:
                    self.failed_batches += 1
                self.pending_batches -= 1
                self._completion.notify_all()

        def flush(self):
            # Serialize native flush dispatch to count exactly one pending batch.
            with self._flush_lock:
                with self._lock:
                    if not self._buffer:
                        return
                    self.pending_batches += 1
                try:
                    super().flush()
                except Exception:
                    with self._completion:
                        self.pending_batches -= 1
                        self.failed_batches += 1
                        self._completion.notify_all()
                    raise

        def wait(self, timeout):
            # Every max_buffer_items=1 event was already dispatched by the SDK.
            with self._completion:
                return self._completion.wait_for(lambda: self.pending_batches == 0, timeout)

        def diagnostics(self):
            with self._lock:
                return {"failed_batches": self.failed_batches, "pending_batches": self.pending_batches}

    class SingleAttemptFlagsmith(Flagsmith):
        def _initialise_events(self, environment_key, enable_events, event_processor_config):
            if enable_events:
                self._event_processor = SingleAttemptProcessor(
                    config=event_processor_config, environment_key=environment_key,
                )

    _harden_sdk_transport(event_session)
    client = SingleAttemptFlagsmith(
        environment_key=environment_key,
        api_url=api_url,
        request_timeout_seconds=2,
        retries=Retry(total=0, connect=0, read=0, redirect=0, status=0),
        enable_events=True,
        event_processor_config=EventProcessorConfig(
            max_buffer_items=1,
            **({"events_api_url": events_url} if events_url else {}),
        ),
    )
    _harden_sdk_transport(client.session)
    return client
