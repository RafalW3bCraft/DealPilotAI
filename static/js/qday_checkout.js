'use strict';
(() => {
  const root = document.querySelector('[data-qday-checkout]');
  if (!root) return;
  const status = document.getElementById('qday-status');
  const asset = '0x456569838f1d43009a91eba4263147afd7233483';
  let plan = null;
  let invalidated = false;
  let account = root.dataset.payer || null;
  let paymentAttempted = false;
  let approvalAttempted = false;
  let busy = false;
  let connecting = false;
  const provider = window.ethereum;
  const buttons = () => Array.from(root.querySelectorAll('button'));
  const say = text => { status.textContent = text; };
  const stop = () => {
    invalidated = true; plan = null; buttons().forEach(button => { button.disabled = true; });
    say('Wallet account or network changed. Reload and review the invoice again. No payment success is assumed.');
  };
  async function work(action) {
    if (invalidated || busy) return;
    busy = true;
    const previous = buttons().map(button => [button, button.disabled]);
    previous.forEach(([button]) => { button.disabled = true; });
    say('Checking…');
    try { await action(); }
    catch (error) {
      say(error && error.code === 4001 ? 'Wallet request declined. No payment success is assumed; check your order before retrying.'
        : error instanceof Error ? error.message : 'Request failed. Check the order and try again.');
    } finally {
      busy = false;
      if (!invalidated) previous.forEach(([button, disabled]) => { button.disabled = disabled
        || (button.id === 'qday-pay' && paymentAttempted) || (button.id === 'qday-approve' && approvalAttempted); });
    }
  }
  async function post(endpoint, data) {
    const csrf = await fetch('/api/csrf', {credentials: 'same-origin', cache: 'no-store'});
    if (!csrf.ok) throw new Error('Session check failed. Sign in and reload.');
    const token = await csrf.json();
    const response = await fetch(endpoint, {method: 'POST', credentials: 'same-origin', cache: 'no-store',
      headers: {'Content-Type': 'application/json', 'X-CSRF-Token': token.csrf_token}, body: JSON.stringify(data)});
    const body = await response.json();
    if (!response.ok) throw new Error(body.error || 'Request failed. Reload your order.');
    return body;
  }
  async function wallet(connect = false) {
    if (!provider || typeof provider.request !== 'function') throw new Error('Open this page with an EIP-1193 wallet such as MetaMask.');
    const chain = await provider.request({method: 'eth_chainId'});
    if (typeof chain !== 'string' || chain.toLowerCase() !== '0xabe5') throw new Error('Switch your wallet to QDay Aevum Testnet (44005), then reload.');
    let accounts;
    connecting = connect;
    try { accounts = await provider.request({method: connect ? 'eth_requestAccounts' : 'eth_accounts'}); }
    finally { connecting = false; }
    if (!Array.isArray(accounts) || !/^0x[0-9a-f]{40}$/i.test(accounts[0] || '')) throw new Error('Connect the invoice wallet first.');
    const selected = accounts[0].toLowerCase();
    if (account && account.toLowerCase() !== selected) throw new Error('The selected wallet is not this invoice’s payer. Select the correct account and reload.');
    account = selected;
    if (invalidated) throw new Error('Wallet changed. Reload and review again.');
    return selected;
  }
  const word = value => value.replace(/^0x/, '').toLowerCase().padStart(64, '0');
  function checkedPlan(value) {
    const payer = root.dataset.payer, router = root.dataset.router, recipient = root.dataset.recipient;
    const amount = root.dataset.amount, deadline = root.dataset.deadline;
    if (!/^\d+$/.test(amount) || !/^\d+$/.test(deadline) || !/^0x[0-9a-f]{64}$/i.test(value.nonce || '')) throw new Error('Invalid invoice instructions. Do not sign.');
    const approval = '0x095ea7b3' + word(router) + BigInt(amount).toString(16).padStart(64, '0');
    const payment = '0x503b584b' + word(value.nonce) + word(recipient) + BigInt(amount).toString(16).padStart(64, '0') + BigInt(deadline).toString(16).padStart(64, '0');
    if (value.invoice_id !== root.dataset.order || value.protocol !== 'qday-invoice-router-v1'
      || value.chain_id !== 44005 || value.token !== asset || value.decimals !== 6 || value.payer !== payer
      || value.merchant !== recipient || value.amount_atomic !== amount || String(value.deadline) !== deadline
      || value.broadcast !== false || value.requires_buyer_approval !== true
      || value.approval?.from !== payer || value.approval?.to !== asset || value.approval?.value !== '0x0' || value.approval?.data !== approval
      || value.payment?.from !== payer || value.payment?.to !== router || value.payment?.value !== '0x0' || value.payment?.data !== payment) {
      throw new Error('Wallet instructions differ from the displayed invoice. Do not sign.');
    }
    return value;
  }
  function livePlan() {
    if (!plan || invalidated || Date.now() >= Number(root.dataset.deadline) * 1000) throw new Error('Instructions unavailable or expired. Reconcile any submitted transaction; do not send another payment.');
    return plan;
  }
  root.querySelectorAll('time[data-unix-seconds]').forEach(element => {
    const date = new Date(Number(element.dataset.unixSeconds) * 1000);
    if (!Number.isNaN(date.getTime())) { element.dateTime = date.toISOString(); element.textContent = date.toLocaleString(); }
  });
  if (window.location.origin !== root.dataset.origin) {
    invalidated = true; buttons().forEach(button => { button.disabled = true; });
    say('Open the configured checkout origin ' + root.dataset.origin + ' before using wallet actions.');
    return;
  }
  if (provider && typeof provider.on === 'function') {
    provider.on('accountsChanged', accounts => {
      // Permission grants may emit this event before eth_requestAccounts resolves.
      const selected = Array.isArray(accounts) && accounts.length >= 1
        && /^0x[0-9a-f]{40}$/i.test(accounts[0]) ? accounts[0].toLowerCase() : null;
      if (selected && ((account && account.toLowerCase() === selected) || (!account && connecting))) account = selected;
      else stop();
    });
    provider.on('chainChanged', stop); provider.on('disconnect', stop);
  }
  document.getElementById('qday-connect')?.addEventListener('click', () => work(async () => {
    const selected = await wallet(true);
    const base = '/api/qday/quotes/' + encodeURIComponent(root.dataset.quote);
    const challenge = await post(base + '/wallet', {address: selected});
    const message = '0x' + Array.from(new TextEncoder().encode(challenge.message)).map(byte => byte.toString(16).padStart(2, '0')).join('');
    await wallet();
    const signature = await provider.request({method: 'personal_sign', params: [message, selected]});
    await wallet();
    await post(base + '/proof', {proof_id: challenge.id, signature});
    const order = await post(base + '/order', {proof_id: challenge.id});
    window.location.assign('/qday/orders/' + encodeURIComponent(order.id));
  }));
  document.getElementById('qday-consent')?.addEventListener('submit', event => {
    event.preventDefault();
    const form = event.currentTarget;
    if (!form.elements.consent.checked) return;
    work(async () => {
      plan = null;
      document.getElementById('qday-wallet-actions').hidden = true;
      await wallet(true);
      const result = await post('/api/qday/orders/' + encodeURIComponent(root.dataset.order) + '/authorize',
        {consent: true, consent_digest: form.dataset.digest});
      if (invalidated) throw new Error('Wallet changed. Reload and review again.');
      plan = checkedPlan(result);
      document.getElementById('qday-wallet-actions').hidden = false;
      document.getElementById('qday-reconcile').hidden = false;
      const cancel = document.getElementById('qday-cancel'); if (cancel) cancel.hidden = true;
      document.getElementById('qday-state').textContent = 'CAPTURE_PENDING · not settled';
      say('Instructions prepared. Review each wallet prompt separately; no transaction has been sent by this action.');
    });
  });
  document.getElementById('qday-approve')?.addEventListener('click', () => work(async () => {
    if (approvalAttempted) throw new Error('Allowance was already requested. Check the wallet before retrying.');
    await wallet(); const current = livePlan();
    approvalAttempted = true;
    const hash = await provider.request({method: 'eth_sendTransaction', params: [{...current.approval, chainId: '0xabe5'}]});
    if (!/^0x[0-9a-f]{64}$/i.test(hash || '')) throw new Error('Wallet result is ambiguous. Check the wallet before retrying.');
    document.getElementById('qday-submitted').textContent = 'Allowance transaction submitted: ' + hash + '. This is not an invoice payment.';
    say('Wait for the allowance transaction to confirm, then choose Pay this test invoice.');
  }));
  document.getElementById('qday-pay')?.addEventListener('click', () => work(async () => {
    if (paymentAttempted) throw new Error('Payment was already requested. Reconcile the transaction before retrying.');
    const current = livePlan(); await wallet();
    const allowance = await provider.request({method: 'eth_call', params: [{to: asset,
      data: '0xdd62ed3e' + word(current.payer) + word(current.payment.to)}, 'latest']});
    if (!/^0x[0-9a-f]{64}$/i.test(allowance || '') || BigInt(allowance) < BigInt(current.amount_atomic)) throw new Error('The exact token allowance is not available yet. Check the approval transaction before paying.');
    await wallet(); livePlan();
    paymentAttempted = true;
    const hash = await provider.request({method: 'eth_sendTransaction', params: [{...current.payment, chainId: '0xabe5'}]});
    if (!/^0x[0-9a-f]{64}$/i.test(hash || '')) throw new Error('Wallet result is ambiguous. Check the wallet before retrying.');
    document.getElementById('qday-tx').value = hash;
    document.getElementById('qday-submitted').textContent = 'Payment submitted: ' + hash + '. Not yet verified by the server.';
    say('Use Verify payment on the server after confirmations. A wallet transaction hash alone does not mark the order paid.');
  }));
  document.getElementById('qday-reconcile')?.addEventListener('submit', event => {
    event.preventDefault(); const form = event.currentTarget;
    work(async () => {
      await post('/api/qday/orders/' + encodeURIComponent(root.dataset.order) + '/reconcile', {tx_hash: form.elements.tx_hash.value.trim()});
      window.location.reload();
    });
  });
  document.getElementById('qday-cancel')?.addEventListener('click', () => work(async () => {
    await post('/api/qday/orders/' + encodeURIComponent(root.dataset.order) + '/cancel', {});
    window.location.reload();
  }));
})();
