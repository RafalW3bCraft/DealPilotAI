"""Real Chromium and isolated PostgreSQL; identities/model/chains are doubles."""
import threading

import pytest
from playwright.sync_api import expect, sync_playwright
from sqlalchemy import text
from werkzeug.serving import make_server

from tests.commerce.test_platform_routes import platform  # noqa: F401
from tests.e2e.test_platform_journeys import signed_context
from tests.integration.test_reactive_workspace import workspace  # noqa: F401
from tests.integration.test_reactive_operating_advice import operating, dispatch  # noqa: F401
from tests.integration.test_reactive_advice_postgres import workflow  # noqa: F401
from tests.integration.test_tenant_reservations_postgres import postgres_inventory  # noqa: F401


@pytest.fixture
def reactive_server(workspace):
    app, state = workspace
    dispatch(state)
    with state[0].engine.begin() as conn:
        conn.execute(text('UPDATE merchant_identity_organizations SET name=:name'),
                     {'name':'<svg onload="alert(1)">Sample store</svg>'})
    server = make_server('127.0.0.1', 0, app, threaded=True)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        yield app, f'http://127.0.0.1:{server.server_port}', state
    finally:
        server.shutdown()
        thread.join(timeout=5)


@pytest.mark.parametrize('width', [320,1280])
def test_private_reactive_history_mobile_keyboard_and_escaped_content(reactive_server, width):
    app, url, state = reactive_server
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch()
        context = signed_context(browser, app, 'merchant')
        page = context.new_page()
        page.set_viewport_size({'width':width,'height':844})
        errors,dialogs = [],[]
        page.on('pageerror', lambda error:errors.append(str(error)))
        page.on('dialog', lambda dialog:(dialogs.append(dialog.message),dialog.dismiss()))
        page.goto(url+'/workspace/reactive')
        expect(page.get_by_role('heading',name='Reactive PriceGuard',exact=True)).to_be_visible()
        expect(page.get_by_role('heading',name='Isolated sample profile',exact=True)).to_be_visible()
        expect(page.get_by_text('Historical observation:',exact=False)).to_be_visible()
        expect(page.locator('svg[onload]')).to_have_count(0)
        page.get_by_text('Correlated transaction references',exact=True).focus()
        page.keyboard.press('Enter')
        expect(page.locator('a[href^="https://sepolia.basescan.org/tx/"]')).to_be_visible()
        assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
        assert context.request.get(url+'/api/workspace/reactive/'+state[7]['organization_id']).status==200
        public = browser.new_context()
        assert public.request.get(url+'/api/workspace/reactive/'+state[7]['organization_id']).status==401
        assert errors==[] and dialogs==[]
        public.close();context.close();browser.close()
