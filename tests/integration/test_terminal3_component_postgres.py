"""Opt-in local proof across Flask, PostgreSQL and the actual WASI release.

Only synthetic tenant, identity, credit and KV host imports are supplied.
This harness cannot authorize a website operation or produce a T3 receipt.
"""
import asyncio
from hashlib import sha256
import json
import os
from pathlib import Path

import pytest
from sqlalchemy import select

from commerce.tenant_reservations import tenant_orders
from commerce.terminal3_dispatch import BudgetChecks, VerifiedReceipt, migrate_dispatch
from commerce.terminal3_procurement import prepare_policy
from tests.commerce.test_platform_routes import actor_client, post
from tests.integration.test_tenant_reservations_postgres import postgres_inventory  # noqa: F401
from tests.integration.test_terminal3_dispatch_postgres import SyntheticVerifier
from tests.integration.test_terminal3_procurement_postgres import AGENT
from tests.integration.test_terminal3_review_postgres import paths, review_site  # noqa: F401


RELEASE = 'd79e6355b7ee4afe8416a531565f1c57851b73d46cc90b3355fb852626db112c'
OWNER = bytes.fromhex('01' * 20)
AGENT_ID = bytes.fromhex(AGENT.removeprefix('did:t3n:'))
TENANT = bytes.fromhex('03' * 20)
pytestmark = pytest.mark.skipif(not os.getenv('T3_TEST_WASM'), reason='requires pinned local T3_TEST_WASM')


class LocalVault(SyntheticVerifier):
    """Controlled host with the exact reviewed guest bytes and no T3 credentials."""

    def __init__(self, clock):
        from wasmtime import Engine, Store, WasiConfig
        from wasmtime.component import Component, Linker
        super().__init__()
        binary = Path(os.environ['T3_TEST_WASM']).read_bytes()
        if sha256(binary).hexdigest() != RELEASE:
            raise ValueError('Re-review the binary before changing the pin')
        engine = Engine()
        self.store = Store(engine)
        self.store.set_wasi(WasiConfig())
        self.values = {}
        self.actor = OWNER
        self.expiry = int(clock()) + 120
        self.component = Component(engine, binary)
        linker = Linker(engine)
        linker.add_wasip2()
        with linker.root() as root:
            with root.add_instance('host:tenant/tenant-context@2.0.0') as tenant:
                tenant.add_func('tenant-did', lambda _: TENANT)
                tenant.add_func('calling-user-did', lambda _: OWNER)
                tenant.add_func('authenticated-did', lambda _: self.actor)
                tenant.add_func('is-delegated', lambda _: self.actor != OWNER)
                tenant.add_func('delegated-functions', lambda _: ['check'] if self.active else [])
                tenant.add_func('cluster-timestamp-secs', lambda _: int(clock()))
            with root.add_instance('host:interfaces/kv-store@2.4.0') as kv:
                kv.add_func('get', lambda _, name, key: self.values.get((name, key)))
                kv.add_func('put', lambda _, name, key, value: self.values.__setitem__((name, key), value))
                kv.add_func('delete', lambda _, name, key: self.values.pop((name, key), None) is not None)
        self.instance = linker.instantiate(self.store, self.component)

    def call(self, operation, payload, actor):
        from wasmtime.component import Record
        self.actor = actor
        api = self.component.get_export_index('z:dealpilot-procurement/contracts@0.1.0')
        assert api is not None
        function = self.instance.get_func(self.store, self.component.get_export_index(operation, api))
        data = Record()
        data.input = json.dumps(payload).encode()
        data.context = None
        setattr(data, 'user-profile', None)
        raw = function(self.store, data)
        function.post_return(self.store)
        return json.loads(raw) if isinstance(raw, bytes) else raw

    async def check(self, request):
        self.calls.append(request)
        answer = self.call('check', {'quote_commitment': request.commitment}, AGENT_ID)
        if (type(answer) is not dict or set(answer) != {'allowed', 'quote_commitment'}
                or answer['quote_commitment'] != request.commitment or type(answer['allowed']) is not bool):
            raise ValueError('Unexpected local result')
        digest = sha256(b'local-only:' + request.request_id.encode() + json.dumps(answer).encode()).hexdigest()
        return VerifiedReceipt(request, digest, 0, answer['allowed'])

    async def lookup(self, request):
        self.lookups.append(request)
        raise AssertionError('No provider lookup in this harness')


@pytest.mark.parametrize(('limit', 'expected'), [(1250, True), (1249, False)], ids=['within-limit', 'over-limit'])
def test_held_quote_to_wasm_and_withdrawal(review_site, limit, expected):
    app, quote = review_site
    service = app.extensions['tenant_reservations']
    migrate_dispatch(service.engine)
    gate = app.extensions['t3_quote_review']
    buyer = actor_client(app, 'buyer')
    page, api = paths(quote)
    code = buyer.get(page).text.split('data-review="')[1].split('"')[0]
    consent = post(buyer, api + '/confirm', {'review': code, 'consent': True})
    assert consent.json == {'consent': 'recorded', 'invocation_authorized': False}
    policy = prepare_policy(service, 'buyer', quote, agent_did=AGENT, budget_minor=limit)
    assert policy['quote']['total_minor'] == 1250
    commitment = policy['quote']['commitment']
    assert gate.check('buyer', quote)['commitment'] == commitment
    host = LocalVault(service.clock)
    try:
        assert host.call('store', policy, OWNER) == {'stored': True}
        assert list(host.values) == [('z:' + TENANT.hex() + ':procurement-policy', OWNER + bytes.fromhex(commitment))]
        request = {'quote_commitment': commitment}
        assert host.call('check', request, TENANT) == 'Caller denied'
        def dispatcher():
            return BudgetChecks(gate, host, credit_limit=1, per_check=1)
        outcome = asyncio.run(dispatcher().dispatch('buyer', quote))
        assert outcome['state'] == 'completed' and outcome['allowed'] is expected
        assert asyncio.run(dispatcher().dispatch('buyer', quote)) == outcome
        assert len(host.calls) == 1
        assert post(buyer, api + '/withdraw', {}).json['consent'] == 'withdrawn'
        hidden = asyncio.run(dispatcher().reconcile('buyer', quote))
        assert hidden['state'] == 'withheld' and hidden['allowed'] is None
        host.active = False
        assert host.call('check', request, AGENT_ID) == 'Caller denied'
        assert host.call('forget', request, OWNER) == {'deleted': True}
        assert host.values == {}
        assert not host.lookups and len(host.calls) == 1
        assert service.get('buyer', quote)['payment_status'] == 'UNPAID'
        with service.engine.connect() as conn:
            assert conn.scalar(select(tenant_orders.c.id).where(tenant_orders.c.quote_id == quote)) is None
        print(json.dumps(dict(runtime='local-wasmtime', host='synthetic', quote_usd='12.50',
                              allowed=outcome['allowed'], sends=len(host.calls), after_withdrawal=hidden['state'],
                              revoked='Caller denied', policy_deleted=True, payment='UNPAID')))
    finally:
        host.store.close()


def test_refuse_unreviewed_component_before_load(tmp_path, monkeypatch):
    binary = tmp_path / 'changed.wasm'
    binary.write_bytes(b'not the reviewed release')
    monkeypatch.setenv('T3_TEST_WASM', str(binary))
    with pytest.raises(ValueError, match='Re-review'):
        LocalVault(lambda: 0)
