"""Request correlation without bodies, cookies, query strings or payment data."""
import json
import logging
import time
from uuid import uuid4
from flask import g,request


def register_observability(app):
    @app.before_request
    def start_request():
        # Do not trust a caller-supplied correlation value in log output.
        g.correlation_id=uuid4().hex
        g.request_started=time.monotonic()

    @app.after_request
    def finish_request(response):
        response.headers['X-Correlation-ID']=g.correlation_id
        logging.getLogger('dealpilot.requests').info(json.dumps({
            'event':'http_request','correlation_id':g.correlation_id,
            'method':request.method,'route':request.url_rule.rule if request.url_rule else 'unmatched',
            'status':response.status_code,'duration_ms':round((time.monotonic()-g.request_started)*1000),
        },separators=(',',':')))
        return response
