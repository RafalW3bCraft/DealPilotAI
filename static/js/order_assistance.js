/* Private account facts remain in memory and are rendered only as text. */
(function () {
  'use strict';
  var launch = document.getElementById('oa-widget-open');
  var dialog = document.getElementById('oa-widget-dialog');
  if (launch && dialog) {
    launch.addEventListener('click', function () { dialog.showModal(); });
    document.getElementById('oa-widget-close').addEventListener('click', function () { dialog.close(); });
    dialog.addEventListener('close', function () { launch.focus(); });
  }
  var app = document.getElementById('oa-app');
  if (!app) return;
  function el(id) { return document.getElementById('oa-' + id); }
  var record = el('record'), topic = el('topic'), feedback = el('feedback');
  var current = null, records = [], busy = false, requestKey = null;
  var lifecycleEpoch = 0, activeRequests = new Set();
  var kinds = ['goods', 'qday', 'service', 'reservation'];

  function message(text, error) {
    feedback.textContent = text;
    feedback.dataset.error = error ? 'true' : 'false';
  }
  function safeLink(link, value) {
    link.hidden = true;
    link.removeAttribute('href');
    if (typeof value !== 'string' || !value.startsWith('/') || value.startsWith('//')) return;
    try {
      var url = new URL(value, window.location.origin);
      if (url.origin !== window.location.origin || url.username || url.password) return;
      link.setAttribute('href', url.pathname + url.search + url.hash);
      link.hidden = false;
    } catch (_) { /* An invalid URL never becomes a link. */ }
  }
  function selection() {
    return records.find(function (item) { return item.kind + ':' + item.id === record.value; });
  }
  function updateControls() {
    record.disabled = busy || records.length === 0;
    topic.disabled = busy || !selection();
    el('reload').disabled = busy;
    var cancel = current && current.can_cancel === true;
    var support = current && (current.can_return_request === true || current.can_refund_request === true);
    el('cancel-form').hidden = !cancel;
    el('support-form').hidden = !support;
    el('cancel-consent').disabled = busy || !cancel;
    el('cancel-submit').disabled = busy || !cancel || !el('cancel-consent').checked;
    el('request-type').disabled = busy || !support;
    el('reason').disabled = busy || !support;
    el('support-consent').disabled = busy || !support;
    el('support-submit').disabled = busy || !support || !el('support-consent').checked || !el('reason').value.trim();
  }
  function setBusy(value) {
    busy = value;
    app.setAttribute('aria-busy', String(value));
    updateControls();
  }
  function resetConsent() {
    el('cancel-consent').checked = false;
    el('support-consent').checked = false;
  }
  function checkEpoch(expected) {
    if (expected !== lifecycleEpoch) throw new Error('This account view is no longer active.');
  }
  async function post(path, body, expectedEpoch) {
    checkEpoch(expectedEpoch);
    var controller = new AbortController(), timedOut = false;
    activeRequests.add(controller);
    var timer = window.setTimeout(function () { timedOut = true; controller.abort(); }, 15000);
    function checkRequest() {
      checkEpoch(expectedEpoch);
      if (timedOut) throw new Error('The request deadline expired.');
    }
    try {
      var csrfResponse = await fetch('/api/csrf', {credentials: 'same-origin', cache: 'no-store', redirect: 'error', signal: controller.signal});
      checkRequest();
      if (!csrfResponse.ok) throw new Error('Could not verify your session. Reload records and sign in again if needed.');
      var csrf = await csrfResponse.json();
      checkRequest();
      if (typeof csrf.csrf_token !== 'string' || !csrf.csrf_token) throw new Error('Session verification failed. Reload the page.');
      var response = await fetch(path, {
        method: 'POST', credentials: 'same-origin', cache: 'no-store', redirect: 'error', signal: controller.signal,
        headers: {'Content-Type': 'application/json', 'X-CSRF-Token': csrf.csrf_token},
        body: JSON.stringify(body)
      });
      checkRequest();
      var data;
      try { data = await response.json(); } catch (_) { throw new Error('The server returned an unreadable response. Try again.'); }
      checkRequest();
      if (!response.ok) {
        var error = new Error(typeof data.error === 'string' ? data.error : 'The request could not be completed. Try again.');
        error.status = response.status;
        throw error;
      }
      return data;
    } catch (error) {
      checkEpoch(expectedEpoch);
      if (timedOut) {
        if (path.endsWith('/support')) throw new Error('The request timed out. It may have arrived; its outcome is unknown. Retry this unchanged merchant request to use the same request key.');
        if (path.endsWith('/cancel')) throw new Error('The cancellation timed out. It may have arrived; its outcome is unknown. Refresh the current status before confirming another cancellation.');
        throw new Error('The status request timed out. Reload records or choose the help topic again to check the current status.');
      }
      throw error;
    } finally {
      window.clearTimeout(timer);
      activeRequests.delete(controller);
    }
  }
  function explainError(error) {
    return error instanceof TypeError ? 'Connection failed. Check your connection and try again.' : error.message;
  }
  function assertTools(data) {
    if (!data || data.mode !== 'verified_account_tools' || data.ai_provider_used !== false) {
      throw new Error('Verified account status could not be confirmed. Reload records to try again.');
    }
  }
  function renderStatus(data) {
    assertTools(data);
    var chosen = selection(), facts = data.facts;
    if (!chosen || !facts || facts.kind !== chosen.kind || facts.id !== chosen.id) {
      throw new Error('The selected record could not be confirmed. Reload records.');
    }
    current = data;
    el('details').hidden = false;
    el('explanation').textContent = typeof data.message === 'string' ? data.message : 'Verified account status.';
    var list = el('facts');
    list.replaceChildren();
    var fields = [['title', 'Title'], ['kind', 'Record type'], ['state', 'Status'], ['payment_status', 'Payment'],
      ['fulfillment_state', 'Fulfillment'], ['currency', facts.kind === 'qday' ? 'Catalog reference currency' : 'Currency'],
      ['total', facts.kind === 'qday' ? 'Catalog reference total' : 'Total'], ['version', 'Version']];
    if (facts.kind === 'qday') {
      fields.push(['amount_atomic', 'Invoice amount (atomic units)'], ['asset_decimals', 'Asset decimals'], ['chain_id', 'Test network chain ID']);
    }
    fields.forEach(function (field) {
      var value = facts[field[0]];
      if (value === undefined || value === null || typeof value === 'object') return;
      var term = document.createElement('dt'), description = document.createElement('dd');
      term.textContent = field[1];
      description.textContent = String(value);
      list.append(term, description);
    });
    safeLink(el('record-link'), data.url);
    var returnOption = el('request-type').querySelector('[value="return"]');
    var refundOption = el('request-type').querySelector('[value="refund"]');
    returnOption.disabled = data.can_return_request !== true;
    refundOption.disabled = data.can_refund_request !== true;
    if (el('request-type').selectedOptions[0].disabled) {
      el('request-type').value = data.can_return_request === true ? 'return' : 'refund';
    }
    updateControls();
  }
  async function getStatus(expectedEpoch) {
    var chosen = selection();
    if (!chosen) return;
    var data = await post('/api/assistant/help', {topic: topic.value, kind: chosen.kind, id: chosen.id}, expectedEpoch);
    checkEpoch(expectedEpoch);
    renderStatus(data);
  }
  async function loadStatus() {
    var expectedEpoch = lifecycleEpoch;
    current = null;
    resetConsent();
    el('details').hidden = true;
    el('conversation-link').hidden = true;
    setBusy(true);
    message('Checking current status…');
    try {
      await getStatus(expectedEpoch);
      checkEpoch(expectedEpoch);
      message('Current account status verified. Review details before choosing an action.');
    } catch (error) { if (expectedEpoch === lifecycleEpoch) message(explainError(error), true); }
    finally { if (expectedEpoch === lifecycleEpoch) setBusy(false); }
  }
  async function loadRecords() {
    var expectedEpoch = lifecycleEpoch;
    current = null;
    records = [];
    record.replaceChildren(new Option('Choose an order or request', ''));
    el('details').hidden = true;
    resetConsent();
    requestKey = null;
    setBusy(true);
    message('Loading your records…');
    try {
      var data = await post('/api/assistant/help', {topic: 'overview'}, expectedEpoch);
      checkEpoch(expectedEpoch);
      assertTools(data);
      if (!Array.isArray(data.records)) throw new Error('Account records could not be read. Try again.');
      records = data.records.filter(function (item) {
        return item && kinds.includes(item.kind) && typeof item.id === 'string' && /^[a-f0-9]{32}$/.test(item.id);
      });
      records.forEach(function (item) {
        var label = (typeof item.title === 'string' ? item.title : item.kind) + ' · ' + item.kind + ' · ' + (typeof item.state === 'string' ? item.state : 'Unknown');
        record.add(new Option(label, item.kind + ':' + item.id));
      });
      message(records.length ? 'Choose an order or request to check its current status.' : 'No account orders or requests were found.');
    } catch (error) { if (expectedEpoch === lifecycleEpoch) message(explainError(error), true); }
    finally { if (expectedEpoch === lifecycleEpoch) { el('reload').hidden = false; setBusy(false); } }
  }
  function actionPath(action) {
    var chosen = selection();
    return '/api/assistant/orders/' + chosen.kind + '/' + chosen.id + '/' + action;
  }
  function newKey() {
    if (typeof crypto.randomUUID === 'function') return crypto.randomUUID();
    var bytes = crypto.getRandomValues(new Uint8Array(16));
    bytes[6] = (bytes[6] & 15) | 64;
    bytes[8] = (bytes[8] & 63) | 128;
    var hex = Array.from(bytes, function (byte) { return byte.toString(16).padStart(2, '0'); }).join('');
    return hex.slice(0, 8) + '-' + hex.slice(8, 12) + '-' + hex.slice(12, 16) + '-' + hex.slice(16, 20) + '-' + hex.slice(20);
  }
  record.addEventListener('change', function () {
    requestKey = null;
    el('reason').value = '';
    if (selection()) loadStatus();
    else { current = null; el('details').hidden = true; resetConsent(); updateControls(); }
  });
  topic.addEventListener('change', loadStatus);
  el('reload').addEventListener('click', loadRecords);
  ['cancel-consent', 'support-consent'].forEach(function (id) { el(id).addEventListener('change', updateControls); });
  ['reason', 'request-type'].forEach(function (id) {
    el(id).addEventListener('input', function () {
      requestKey = null;
      el('support-consent').checked = false;
      el('conversation-link').hidden = true;
      updateControls();
    });
  });
  el('cancel-form').addEventListener('submit', async function (event) {
    event.preventDefault();
    if (busy || !current || current.can_cancel !== true || !el('cancel-consent').checked) return;
    var expectedEpoch = lifecycleEpoch;
    var facts = current.facts;
    setBusy(true);
    message('Submitting your cancellation…');
    try {
      var data = await post(actionPath('cancel'), {consent: true, expected_state: facts.state, version: facts.version}, expectedEpoch);
      checkEpoch(expectedEpoch);
      resetConsent();
      renderStatus(data);
      message('Cancellation recorded. Review the updated status.');
    } catch (error) {
      if (expectedEpoch !== lifecycleEpoch) return;
      resetConsent();
      if (error.status === 409 || error.status === 400) {
        current = null;
        try {
          await getStatus(expectedEpoch);
          checkEpoch(expectedEpoch);
          message('The order changed. Review the refreshed status and confirm again if you still want to cancel.', true);
        } catch (refreshError) {
          if (expectedEpoch === lifecycleEpoch) { el('details').hidden = true; message(explainError(refreshError), true); }
        }
      } else { message(explainError(error), true); }
    } finally { if (expectedEpoch === lifecycleEpoch) setBusy(false); }
  });
  el('support-form').addEventListener('submit', async function (event) {
    event.preventDefault();
    var type = el('request-type').value, reason = el('reason').value.trim();
    if (busy || !current || !el('support-consent').checked || !reason ||
        (type === 'return' ? current.can_return_request !== true : current.can_refund_request !== true)) return;
    if (!requestKey) requestKey = newKey();
    var expectedEpoch = lifecycleEpoch;
    setBusy(true);
    message('Sending your private request…');
    try {
      var data = await post(actionPath('support'), {request_type: type, reason: reason, request_key: requestKey, consent: true}, expectedEpoch);
      checkEpoch(expectedEpoch);
      if (data.request_status !== 'REQUESTED' || data.payment_changed !== false || data.refund_executed !== false) {
        throw new Error('The merchant request could not be confirmed. Retry to check the same request.');
      }
      el('support-consent').checked = false;
      safeLink(el('conversation-link'), data.conversation_url);
      message('Your request was sent to the merchant for review. No payment was changed and no refund was executed.');
    } catch (error) { if (expectedEpoch === lifecycleEpoch) message(explainError(error), true); }
    finally { if (expectedEpoch === lifecycleEpoch) setBusy(false); }
  });
  window.addEventListener('pagehide', function () {
    lifecycleEpoch += 1;
    activeRequests.forEach(function (controller) { controller.abort(); });
    current = null;
    records = [];
    requestKey = null;
    resetConsent();
    record.replaceChildren(new Option('Choose an order or request', ''));
    el('facts').replaceChildren();
    el('explanation').textContent = '';
    el('reason').value = '';
    el('details').hidden = true;
    safeLink(el('record-link'), null);
    safeLink(el('conversation-link'), null);
    message('Loading your records…');
    setBusy(true);
  });
  window.addEventListener('pageshow', function (event) { if (event.persisted) loadRecords(); });
  loadRecords();
})();
