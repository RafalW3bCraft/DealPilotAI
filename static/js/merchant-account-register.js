(() => {
  'use strict';
  const form = document.getElementById('merchant-register-form');
  const message = document.getElementById('register-message');
  const button = form.querySelector('button[type="submit"]');
  form.addEventListener('submit', async (event) => {
    event.preventDefault();
    if (!form.reportValidity() || button.disabled) return;
    if (form.elements.password.value !== form.elements.confirm.value) {
      message.textContent = 'Passwords do not match.';
      return;
    }
    button.disabled = true;
    message.textContent = '';
    try {
      const csrfResponse = await fetch('/api/merchant/accounts/csrf', {credentials: 'same-origin', cache: 'no-store'});
      if (!csrfResponse.ok) throw new Error('Session unavailable');
      const csrf = await csrfResponse.json();
      if (typeof csrf.csrf_token !== 'string' || !csrf.csrf_token) throw new Error('Session unavailable');
      const response = await fetch('/api/merchant/invitations/accept', {
        method: 'POST', credentials: 'same-origin',
        headers: {'Content-Type': 'application/json', 'X-CSRF-Token': csrf.csrf_token},
        body: JSON.stringify({token: form.elements.token.value.trim(), password: form.elements.password.value})
      });
      if (!response.ok) throw new Error('Invitation unavailable');
      const data = await response.json();
      if (typeof data.organization_id !== 'string' || !data.organization_id) throw new Error('Invalid response');
      document.getElementById('registered-organization').textContent = data.organization_id;
      document.getElementById('register-result').hidden = false;
      form.reset();
      form.hidden = true;
      message.textContent = '';
    } catch (_) {
      message.textContent = 'Could not create account. Check the invitation and password, or contact your organization owner.';
      button.disabled = false;
    }
  });
})();
