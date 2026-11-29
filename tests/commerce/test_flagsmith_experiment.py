"""Synthetic adapter and official-SDK wire tests; no live account or traffic."""

from concurrent.futures import Future
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
from queue import Queue
import threading
from types import SimpleNamespace

import pytest

from integrations.flagsmith import (
    CONVERSION_EVENT,
    EXPERIMENT_FLAG,
    ExperimentDecision,
    FlagsmithExperiment,
)
from integrations.flagsmith import experiment as adapter

IDENTITY = "a" * 64


class ScriptedClient:
    def __init__(self, *, value="transparent_budget", variant="transparent_budget", enabled=True, enrolled=True):
        self.flag = SimpleNamespace(
            value=value, variant=variant, enabled=enabled,
            experiment=SimpleNamespace(in_experiment=enrolled, id=3),
        )
        self.calls = []

    def get_identity_flags(self, identifier):
        self.calls.append(("evaluate", identifier))
        return self

    def get_flag(self, name):
        assert name == EXPERIMENT_FLAG
        return self.flag

    def track_exposure_event(self, name, **kwargs):
        self.calls.append(("expose", name, kwargs))

    def track_event(self, name, **kwargs):
        self.calls.append(("convert", name, kwargs))


@pytest.mark.parametrize("environ", [
    {},
    {"FLAGSMITH_ENVIRONMENT_KEY": "synthetic-key"},
    {"FLAGSMITH_EXPERIMENT_ENABLED": "true"},
    {"FLAGSMITH_EXPERIMENT_ENABLED": "false", "FLAGSMITH_ENVIRONMENT_KEY": "synthetic-key"},
])
def test_missing_or_disabled_config_never_initialises_sdk(monkeypatch, environ):
    def forbidden(*args):
        pytest.fail("Disabled integration attempted SDK initialisation")
    monkeypatch.setattr(adapter, "_build_sdk_client", forbidden)
    experiment = FlagsmithExperiment.from_environment(environ)
    assert experiment.evaluate(IDENTITY) == ExperimentDecision()
    assert experiment.expose(IDENTITY, "control").attempted is False
    assert experiment.convert(IDENTITY).attempted is False


def test_evaluation_never_exposes_and_keeps_variant_label_separate_from_value():
    client = ScriptedClient(value="transparent_budget", variant="control")
    experiment = FlagsmithExperiment(client)
    decision = experiment.evaluate(IDENTITY)
    assert decision == ExperimentDecision("transparent_budget", "control", True, "flagsmith", "3")
    assert client.calls == [("evaluate", IDENTITY)]
    assert experiment.expose(IDENTITY, decision.variant).status == "submitted_to_sdk"
    assert experiment.convert(IDENTITY).status == "submitted_to_sdk"
    assert client.calls[1:] == [
        ("expose", EXPERIMENT_FLAG, {"identifier": IDENTITY, "value": "control"}),
        ("convert", CONVERSION_EVENT, {"identifier": IDENTITY}),
    ]


@pytest.mark.parametrize("change", [
    {"enabled": False}, {"enabled": 1}, {"value": "unknown"},
    {"value": None}, {"variant": None}, {"variant": "unknown"},
    {"enrolled": False}, {"enrolled": "true"},
])
def test_disabled_unenrolled_or_invalid_assignment_falls_back_untracked(change):
    client = ScriptedClient(**change)
    assert FlagsmithExperiment(client).evaluate(IDENTITY) == ExperimentDecision()
    assert client.calls == [("evaluate", IDENTITY)]


@pytest.mark.parametrize("identity", [None, "", "person@example.test", "shopper_42", "a" * 63, "A" * 64])
def test_non_hmac_identifiers_never_leave_adapter(identity):
    client = ScriptedClient()
    experiment = FlagsmithExperiment(client)
    assert experiment.evaluate(identity) == ExperimentDecision()
    assert experiment.expose(identity, "control").attempted is False
    assert experiment.convert(identity).attempted is False
    assert client.calls == []


def test_sdk_unavailable_or_wrong_version_fails_closed(monkeypatch):
    monkeypatch.setattr(adapter, "version", lambda package: "6.4.0")
    experiment = FlagsmithExperiment.from_environment({
        "FLAGSMITH_EXPERIMENT_ENABLED": "true", "FLAGSMITH_ENVIRONMENT_KEY": "synthetic-key",
    })
    assert experiment.evaluate(IDENTITY) == ExperimentDecision()
    assert experiment.convert(IDENTITY).attempted is False


def test_sdk_errors_have_sanitized_outcomes_and_no_logs(caplog):
    class BrokenClient(ScriptedClient):
        def get_identity_flags(self, identifier):
            raise RuntimeError("SENSITIVE synthetic provider body")

        def track_exposure_event(self, *args, **kwargs):
            raise RuntimeError("SENSITIVE synthetic provider body")

        track_event = track_exposure_event

    experiment = FlagsmithExperiment(BrokenClient())
    assert experiment.evaluate(IDENTITY) == ExperimentDecision()
    assert experiment.expose(IDENTITY, "control").status == "sdk_error"
    assert experiment.convert(IDENTITY).status == "sdk_error"
    assert "SENSITIVE" not in caplog.text


def _sdk_experiment(overrides=None):
    # The local bootstrap directory is named flagsmith too; require the actual SDK.
    pytest.importorskip("flagsmith.analytics", reason="Install requirements-flagsmith.txt for official-SDK wire tests")
    return FlagsmithExperiment.from_environment({
        "FLAGSMITH_EXPERIMENT_ENABLED": "true", "FLAGSMITH_ENVIRONMENT_KEY": "synthetic-key",
        **(overrides or {}),
    })


def _response(body, status=200):
    from requests import Response
    response = Response()
    response.status_code = status
    response._content = json.dumps(body).encode()
    return response


def test_official_sdk_synthetic_wire_evaluates_and_sends_exact_exposure_conversion(monkeypatch):
    experiment = _sdk_experiment()
    assert experiment._client is not None
    import flagsmith.analytics as analytics

    flags_calls, event_calls = [], []

    def identity_post(url, **kwargs):
        flags_calls.append((url, kwargs))
        return _response({"flags": [{
            "enabled": True, "feature_state_value": "transparent_budget",
            "feature": {"id": 17, "name": EXPERIMENT_FLAG}, "variant": "transparent_budget",
            "metadata": {"experiment": {"id": 3, "name": "Track 01", "in_experiment": True}},
        }]})

    def event_post(url, **kwargs):
        event_calls.append((url, kwargs))
        result = Future()
        result.set_result(_response({}))
        return result

    monkeypatch.setattr(experiment._client.session, "post", identity_post)
    monkeypatch.setattr(analytics.session, "post", event_post)
    decision = experiment.evaluate(IDENTITY)
    assert decision == ExperimentDecision("transparent_budget", "transparent_budget", True, "flagsmith", "3")
    assert event_calls == []
    assert flags_calls[0][0].endswith("/identities/")
    assert flags_calls[0][1]["timeout"] == 2
    assert flags_calls[0][1]["json"] == {"identifier": IDENTITY, "traits": []}
    mounted = experiment._client.session.get_adapter(experiment._client.api_url)
    assert mounted.max_retries.total == 0
    assert all(item.max_retries.total == 0 for item in analytics.session.adapters.values())

    assert experiment.expose(IDENTITY, decision.variant).status == "submitted_to_sdk"
    assert experiment.convert(IDENTITY).status == "submitted_to_sdk"
    assert len(event_calls) == 2
    payloads = [json.loads(kwargs["data"])["events"][0] for _, kwargs in event_calls]
    assert [item["event"] for item in payloads] == ["$flag_exposure", "cart_quote_created"]
    assert [item["feature_name"] for item in payloads] == [EXPERIMENT_FLAG, None]
    assert [item["value"] for item in payloads] == ["transparent_budget", None]
    for (url, kwargs), payload in zip(event_calls, payloads):
        assert url == "https://events.api.flagsmith.com/v1/events"
        assert kwargs["timeout"] == 3
        assert kwargs["headers"]["X-Environment-Key"] == "synthetic-key"
        assert payload["identifier"] == IDENTITY
        assert payload["traits"] is None
        assert payload["metadata"] == {"sdk_version": "6.3.0"}
        assert isinstance(payload["timestamp"], int)
    processor = experiment._client._event_processor
    assert isinstance(processor, analytics.EventProcessor)
    assert processor._max_buffer == 1
    assert processor._timer is None
    assert processor._buffer == []


def test_official_sdk_drops_failed_batch_without_timer_retry_or_sensitive_logs(monkeypatch, caplog):
    experiment = _sdk_experiment()
    assert experiment._client is not None
    import flagsmith.analytics as analytics
    calls = []

    def event_post(url, **kwargs):
        calls.append(json.loads(kwargs["data"])["events"])
        result = Future()
        result.set_exception(RuntimeError("SENSITIVE synthetic request details"))
        return result

    monkeypatch.setattr(analytics.session, "post", event_post)
    assert experiment.expose(IDENTITY, "control").status == "submitted_to_sdk"
    assert experiment.diagnostics["failed_batches"] == 1
    assert experiment.convert(IDENTITY).status == "submitted_to_sdk"
    assert experiment.diagnostics["failed_batches"] == 2
    processor = experiment._client._event_processor
    processor.flush()
    assert len(calls) == 2
    assert [batch[0]["event"] for batch in calls] == ["$flag_exposure", "cart_quote_created"]
    assert all(len(batch) == 1 for batch in calls)
    assert processor._buffer == []
    assert processor._timer is None
    assert "SENSITIVE" not in caplog.text


@pytest.mark.parametrize("experiment_id", [None, "", True, 0, -1, "a" * 81, "unsafe/id", [], {}])
def test_invalid_experiment_metadata_id_cannot_enroll(experiment_id):
    client = ScriptedClient()
    client.flag.experiment.id = experiment_id
    assert FlagsmithExperiment(client).evaluate(IDENTITY) == ExperimentDecision()


@pytest.mark.parametrize("api,events", [
    ("http://flagsmith.example.test/api/v1/", "https://events.example.test/"),
    ("https://api.example.test/api/v1/", "http://events.example.test/"),
    ("http://localhost.evil.test/api/v1/", "http://localhost/"),
    ("https://user:password@example.test/api/v1/", "https://events.example.test/"),
    ("https://api.example.test/?token=secret", "https://events.example.test/"),
    ("https://api.example.test/#secret", "https://events.example.test/"),
    ("https://api.example.test:wrong/", "https://events.example.test/"),
    ("file:///api/v1/", "https://events.example.test/"),
    ("https://api.example.test/api/v1/", ""),
    ("", "http://127.0.0.1/api/"),
    ("https://api.example.test/\nsecret", "https://events.example.test/"),
    ("https://api.example.test/api/../v1/", "https://events.example.test/"),
    ("https://api.example.test/api/%2e%2e/v1/", "https://events.example.test/"),
    ("https://api.example.test//api/v1/", "https://events.example.test/"),
    ("https://api.example.test/api%2fv1/", "https://events.example.test/"),
])
def test_invalid_or_partial_endpoint_config_fails_closed_without_sdk_init(monkeypatch, api, events):
    def forbidden(*args, **kwargs):
        pytest.fail("Invalid endpoint configuration reached SDK")
    monkeypatch.setattr(adapter, "_build_sdk_client", forbidden)
    experiment = FlagsmithExperiment.from_environment({
        "FLAGSMITH_EXPERIMENT_ENABLED": "true", "FLAGSMITH_ENVIRONMENT_KEY": "synthetic-key",
        "FLAGSMITH_API_URL": api, "FLAGSMITH_EVENTS_API_URL": events,
    })
    assert experiment.evaluate(IDENTITY) == ExperimentDecision()
    assert experiment.diagnostics["configuration"] == "invalid_config"


@pytest.mark.parametrize("value", [
    "https://flagsmith.example.test/api/v1/", "http://127.0.0.1:8000/api/",
    "http://localhost:8000/", "http://[::1]:8000/api/",
])
def test_endpoint_validation_accepts_https_and_explicit_loopback(value):
    assert adapter._validated_url(value) == value


@pytest.fixture
def local_flagsmith_server(monkeypatch):
    """A synthetic local responder, never a live Flagsmith account or service."""
    monkeypatch.setenv("NO_PROXY", "127.0.0.1,localhost")
    records = Queue()
    event_status = [200]

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *args):
            pass

        def do_POST(self):
            body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
            records.put((self.path, self.headers.get("X-Environment-Key"), body))
            if len(event_status) > 3:
                event_status[3].append(self.headers.get("Authorization"))
            if self.path == "/api/v1/identities/":
                payload = {"flags": [{
                    "enabled": True, "feature_state_value": "transparent_budget",
                    "feature": {"id": 7, "name": EXPERIMENT_FLAG}, "variant": "transparent_budget",
                    "metadata": {"experiment": {"id": 3, "name": "Synthetic", "in_experiment": True}},
                }]}
                status = event_status[2] if len(event_status) > 2 else 200
            else:
                payload, status = {}, event_status[0]
            response = json.dumps(payload).encode()
            self.send_response(status)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(response)))
            if 300 <= status < 400 and len(event_status) > 1:
                self.send_header("Location", event_status[1])
            self.end_headers()
            self.wfile.write(response)

    server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    base = f"http://127.0.0.1:{server.server_port}"
    try:
        yield base, records, event_status
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=2)


def test_official_sdk_real_loopback_http_serialization_and_bounded_close(local_flagsmith_server):
    base, records, _ = local_flagsmith_server
    experiment = _sdk_experiment({
        "FLAGSMITH_API_URL": base + "/api/v1/", "FLAGSMITH_EVENTS_API_URL": base + "/api/",
    })
    try:
        decision = experiment.evaluate(IDENTITY)
        assert decision.value == "transparent_budget"
        assert decision.enrolled is True
        path, key, body = records.get(timeout=2)
        assert (path, key) == ("/api/v1/identities/", "synthetic-key")
        assert body == {"identifier": IDENTITY, "traits": []}
        assert records.empty()
        assert experiment.expose(IDENTITY, decision.variant).status == "submitted_to_sdk"
        assert experiment.convert(IDENTITY).status == "submitted_to_sdk"
        assert experiment.flush(timeout=3.5) is True
        rows = [records.get(timeout=2) for _ in range(2)]
        events = {body["events"][0]["event"]: body["events"][0] for _, _, body in rows}
        assert all(path == "/api/v1/events" and key == "synthetic-key" for path, key, _ in rows)
        assert set(events) == {"$flag_exposure", "cart_quote_created"}
        assert events["$flag_exposure"]["feature_name"] == EXPERIMENT_FLAG
        assert events["$flag_exposure"]["value"] == "transparent_budget"
        assert all(event["identifier"] == IDENTITY for event in events.values())
        assert all(event["traits"] is None for event in events.values())
        assert experiment.diagnostics["failed_batches"] == 0
        assert experiment.diagnostics["pending_batches"] == 0
    finally:
        assert experiment.close() is True
    assert experiment.evaluate(IDENTITY) == ExperimentDecision()
    assert experiment.expose(IDENTITY, "control").attempted is False
    assert experiment.convert(IDENTITY).attempted is False
    assert experiment.diagnostics["closed"] is True
    assert records.empty()


def test_official_sdk_loopback_rejection_is_dropped_without_retry(local_flagsmith_server, caplog):
    base, records, event_status = local_flagsmith_server
    event_status[0] = 503
    experiment = _sdk_experiment({
        "FLAGSMITH_API_URL": base + "/api/v1/", "FLAGSMITH_EVENTS_API_URL": base + "/api/",
    })
    try:
        assert experiment.expose(IDENTITY, "control").status == "submitted_to_sdk"
        assert experiment.flush() is True  # Settled failed request, not delivery proof.
        assert experiment.diagnostics["failed_batches"] == 1
        assert experiment.diagnostics["pending_batches"] == 0
        assert records.get(timeout=2)[0] == "/api/v1/events"
        assert experiment.flush() is True
        assert experiment._client._event_processor._timer is None
        assert experiment._client._event_processor._buffer == []
        assert records.empty()
        assert "synthetic-key" not in caplog.text
        assert IDENTITY not in caplog.text
    finally:
        experiment.close()


def test_flush_wait_is_bounded_and_close_never_replays_pending_requests(monkeypatch):
    experiment = _sdk_experiment()
    import flagsmith.analytics as analytics
    future, calls = Future(), []

    def pending_post(url, **kwargs):
        calls.append(url)
        return future

    monkeypatch.setattr(analytics.session, "post", pending_post)
    experiment.expose(IDENTITY, "control")
    assert experiment.diagnostics["pending_batches"] == 1
    assert experiment.flush(timeout=0.01) is False
    assert experiment.flush(timeout=float("nan")) is False
    assert experiment.close(timeout=0) is False
    assert len(calls) == 1
    future.set_result(_response({}))
    assert experiment.flush(timeout=0) is True
    assert experiment.diagnostics["pending_batches"] == 0
    assert len(calls) == 1


@pytest.fixture
def untrusted_http_sink():
    """A second local origin used to detect leaked redirect/proxy requests."""
    records = Queue()

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *args):
            pass

        def do_POST(self):
            body = self.rfile.read(int(self.headers.get("Content-Length", 0)))
            records.put((self.path, dict(self.headers), body))
            self.send_response(200)
            self.send_header("Content-Length", "2")
            self.end_headers()
            self.wfile.write(b"{}")

        do_GET = do_POST
        do_CONNECT = do_POST

    server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        yield f"http://127.0.0.1:{server.server_port}", records
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=2)


@pytest.mark.parametrize("redirect_status", [301, 302, 303, 307, 308])
def test_official_sdk_rejects_cross_origin_redirects_without_forwarding_keys(
    local_flagsmith_server, untrusted_http_sink, caplog, redirect_status,
):
    base, source_records, statuses = local_flagsmith_server
    target, target_records = untrusted_http_sink
    # Evaluation returns valid flag JSON with 307: status must still fail closed.
    statuses[:] = [redirect_status, target + "/stolen", redirect_status]
    experiment = _sdk_experiment({
        "FLAGSMITH_API_URL": base + "/api/v1/", "FLAGSMITH_EVENTS_API_URL": base + "/api/",
    })
    try:
        assert experiment.evaluate(IDENTITY) == ExperimentDecision()
        assert experiment.expose(IDENTITY, "control").status == "submitted_to_sdk"
        assert experiment.flush() is True
        assert experiment.diagnostics["failed_batches"] == 1
        assert {source_records.get(timeout=2)[0] for _ in range(2)} == {
            "/api/v1/identities/", "/api/v1/events",
        }
        assert target_records.empty()
        assert "synthetic-key" not in caplog.text
        assert IDENTITY not in caplog.text
    finally:
        experiment.close()


def test_official_sdk_ignores_ambient_proxy_and_netrc_settings(
    local_flagsmith_server, untrusted_http_sink, monkeypatch, tmp_path,
):
    base, records, statuses = local_flagsmith_server
    statuses[:] = [200, None, 200, []]
    proxy, intercepted = untrusted_http_sink
    for key in ("HTTP_PROXY", "http_proxy", "HTTPS_PROXY", "https_proxy", "ALL_PROXY", "all_proxy"):
        monkeypatch.setenv(key, proxy)
    monkeypatch.setenv("NO_PROXY", "")
    monkeypatch.setenv("no_proxy", "")
    netrc = tmp_path / "synthetic.netrc"
    netrc.write_text("machine 127.0.0.1 login synthetic-user password synthetic-password\n")
    monkeypatch.setenv("NETRC", str(netrc))
    experiment = _sdk_experiment({
        "FLAGSMITH_API_URL": base + "/api/v1/", "FLAGSMITH_EVENTS_API_URL": base + "/api/",
    })
    import flagsmith.analytics as analytics
    try:
        assert experiment._client.session.trust_env is False
        assert analytics.session.trust_env is False
        assert experiment._client.session.proxies == analytics.session.proxies == {}
        decision = experiment.evaluate(IDENTITY)
        assert decision.enrolled is True
        assert experiment.expose(IDENTITY, decision.variant).status == "submitted_to_sdk"
        assert experiment.flush() is True
        assert {records.get(timeout=2)[0] for _ in range(2)} == {
            "/api/v1/identities/", "/api/v1/events",
        }
        assert intercepted.empty()
        assert statuses[3] == [None, None]
        assert experiment.diagnostics["failed_batches"] == 0
    finally:
        experiment.close()


def test_shared_sdk_event_transport_hardening_is_idempotent():
    first = _sdk_experiment()
    import flagsmith.analytics as analytics
    transport = analytics.session
    request = transport.request
    hooks = tuple(transport.hooks["response"])
    second = _sdk_experiment()
    try:
        assert analytics.session is transport
        assert transport.request is request
        assert tuple(transport.hooks["response"]) == hooks
        assert len(hooks) == 1
    finally:
        first.close()
        second.close()


def test_sdk_executor_shutdown_does_not_leave_phantom_pending_batches(monkeypatch, caplog):
    experiment = _sdk_experiment()
    import flagsmith.analytics as analytics

    def unavailable_executor(*args, **kwargs):
        raise RuntimeError("SENSITIVE synthetic executor shutdown detail")

    monkeypatch.setattr(analytics.session.executor, "submit", unavailable_executor)
    try:
        assert experiment.expose(IDENTITY, "control").status == "sdk_error"
        assert experiment.diagnostics["failed_batches"] == 1
        assert experiment.diagnostics["pending_batches"] == 0
        assert experiment.flush(timeout=0) is True
        assert "SENSITIVE" not in caplog.text
    finally:
        experiment.close()
