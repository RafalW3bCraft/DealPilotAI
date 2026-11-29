(() => {
  'use strict';
  async function post(url, data) {
    const tokenResponse = await fetch('/api/merchant/accounts/csrf', {credentials: 'same-origin', cache: 'no-store'});
    if (!tokenResponse.ok) throw new Error('Could not verify your session.');
    const token = await tokenResponse.json();
    if (!token.csrf_token) throw new Error('Could not verify your session.');
    return fetch(url, {method: 'POST', credentials: 'same-origin',
      headers: {'Content-Type': 'application/json', 'X-CSRF-Token': token.csrf_token}, body: JSON.stringify(data)});
  }
  const logout = document.getElementById('account-logout');
  logout.addEventListener('click', async () => {
    logout.disabled = true;
    try {
      const response = await post('/api/merchant/accounts/logout', {});
      if (!response.ok) throw new Error('Sign out failed. Please try again.');
      window.location.assign('/merchant/account/sign-in');
    } catch (_) {
      document.getElementById('account-message').textContent = 'Sign out failed. Please try again.';
      logout.disabled = false;
    }
  });
  const inviteForm = document.getElementById('invitation-form');
  if (inviteForm) inviteForm.addEventListener('submit', async (event) => {
    event.preventDefault();
    const button = inviteForm.querySelector('button[type="submit"]');
    const message = document.getElementById('invitation-message');
    const result = document.getElementById('invitation-result');
    const token = document.getElementById('invitation-token');
    button.disabled = true;
    result.hidden = true;
    token.value = '';
    message.textContent = '';
    try {
      const response = await post('/api/merchant/invitations', {
        email: document.getElementById('invite-email').value.trim(),
        role: document.getElementById('invite-role').value
      });
      if (!response.ok) throw new Error('Invitation failed');
      const data = await response.json();
      if (typeof data.invitation_token !== 'string' || !data.invitation_token) throw new Error('Invitation failed');
      token.value = data.invitation_token;
      result.hidden = false;
      message.textContent = 'Invitation created. Share the code privately.';
    } catch (_) { message.textContent = 'Could not create invitation. Check the email domain and try again.'; }
    finally { button.disabled = false; }
  });
  const createForm = document.getElementById('product-create-form');
  if (createForm) createForm.addEventListener('submit', async (event) => {
    event.preventDefault();
    const button = createForm.querySelector('button[type="submit"]');
    const message = document.getElementById('product-message');
    const value = (id) => document.getElementById(id).value.trim();
    const stock = Number(value('product-stock'));
    if (!Number.isSafeInteger(stock) || stock < 0) { message.textContent = 'Enter valid whole-number stock.'; return; }
    button.disabled = true;
    try {
      const response = await post('/api/merchant/catalog', {product: {
        sku: value('product-sku'), title: value('product-title'), description: value('product-description'),
        category: value('product-category'), price: value('product-price'), currency: 'USD', stock: stock,
        version: 1, source: 'MERCHANT', rights_evidence: value('product-rights'), active: true
      }});
      if (!response.ok) throw new Error('Create failed');
      window.location.reload();
    } catch (_) { message.textContent = 'Could not create the product. Check its details and whether the SKU already exists.'; button.disabled = false; }
  });
  const form = document.getElementById('stock-adjust-form');
  if (!form) return;
  form.addEventListener('submit', async (event) => {
    event.preventDefault();
    const button = form.querySelector('button[type="submit"]');
    const message = document.getElementById('stock-message');
    const select = document.getElementById('stock-sku');
    const delta = Number(document.getElementById('stock-delta').value);
    const version = Number(select.selectedOptions[0].dataset.version);
    if (!Number.isSafeInteger(delta) || delta === 0 || !Number.isSafeInteger(version)) {
      message.textContent = 'Enter a nonzero whole number.'; return;
    }
    button.disabled = true;
    try {
      const response = await post('/api/merchant/catalog/' + encodeURIComponent(select.value) + '/stock', {
        delta: delta, version: version, reason: document.getElementById('stock-reason').value.trim()
      });
      if (!response.ok) throw new Error('Could not update stock. Reload and check your entry.');
      window.location.reload();
    } catch (_) { message.textContent = 'Could not update stock. Reload and check your entry.'; button.disabled = false; }
  });
})();
