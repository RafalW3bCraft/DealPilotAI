"""Security and concurrent initialization regressions for market references."""
import json
import threading
from concurrent.futures import ThreadPoolExecutor
from decimal import Decimal
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.error import HTTPError
from io import BytesIO

import pytest
from flask import Flask

from integrations.coinmarketcap.client import UrllibTransport
from integrations.coinmarketcap.errors import QuoteUnavailable
from web.market_references import _market_service


class Response:
    status = 200

    def __init__(self, raw):
        self.raw = raw

    def __enter__(self):
        return self

    def __exit__(self, *_args):
        pass

    def read(self, size=-1):
        return self.raw if size < 0 else self.raw[:size]


def test_transport_decodes_live_json_as_exact_decimal(monkeypatch):
    raw = b'{"status":{"error_code":"0"},"data":[{"id":1,"symbol":"BTC","quote":[{"symbol":"USD","price":98765.123456789,"last_updated":"2026-11-20T00:00:00.000Z"}]}]}'
    monkeypatch.setattr("integrations.coinmarketcap.client.build_opener", lambda *_: type("Opener", (), {"open": lambda self, *_args, **_kwargs: Response(raw)})())
    status, body = UrllibTransport().send("https://pro-api.coinmarketcap.com/", {})
    assert status == 200
    assert body["data"][0]["quote"][0]["price"] == Decimal("98765.123456789")


def test_transport_preserves_rate_limit_for_non_json_429(monkeypatch):
    def open_request(*_args, **_kwargs):
        raise HTTPError("https://pro-api.coinmarketcap.com/", 429, "limited", {}, BytesIO(b"slow down"))

    monkeypatch.setattr("integrations.coinmarketcap.client.build_opener", lambda *_: type("Opener", (), {"open": open_request})())
    assert UrllibTransport().send("https://pro-api.coinmarketcap.com/", {}) == (429, {})


@pytest.mark.parametrize("raw", [
    b'{"status":{"error_code":0,"error_code":1008},"data":[]}',
    b'{"status":{"error_code":0},"data":[{"id":1,"id":1027}]}',
])
def test_transport_rejects_duplicate_json_keys(monkeypatch, raw):
    monkeypatch.setattr("integrations.coinmarketcap.client.build_opener", lambda *_: type("Opener", (), {"open": lambda self, *_args, **_kwargs: Response(raw)})())
    with pytest.raises(QuoteUnavailable):
        UrllibTransport().send("https://pro-api.coinmarketcap.com/", {})


def test_redirect_never_forwards_api_key():
    observed = []

    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            observed.append((self.path, self.headers.get("X-CMC_PRO_API_KEY")))
            self.send_response(302)
            self.send_header("Location", f"http://127.0.0.1:{self.server.server_port}/leak")
            self.end_headers()
            self.wfile.write(json.dumps({"status": {"error_code": 0}}).encode())

        def log_message(self, *_args):
            pass

    server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        status, _ = UrllibTransport().send(f"http://127.0.0.1:{server.server_port}/redirect", {"X-CMC_PRO_API_KEY": "dummy-secret"})
        assert status == 302
        assert observed == [("/redirect", "dummy-secret")]
    finally:
        server.shutdown()
        thread.join()
        server.server_close()


def test_concurrent_lazy_service_initialization_is_singleton(monkeypatch):
    app = Flask(__name__)
    entered = threading.Event()
    release = threading.Event()
    created = []

    def create(*_args):
        created.append(object())
        entered.set()
        assert release.wait(5)
        return created[-1]

    monkeypatch.setattr("web.market_references.MarketService", create)
    lock = threading.Lock()
    with ThreadPoolExecutor(max_workers=8) as executor:
        jobs = [executor.submit(_market_service, app, lock) for _ in range(8)]
        assert entered.wait(5)
        release.set()
        services = [job.result(timeout=5) for job in jobs]
    assert len(created) == 1
    assert all(service is created[0] for service in services)
