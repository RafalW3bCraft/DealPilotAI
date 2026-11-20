(() => {
  const form = document.getElementById('merchant-account-form');
  const message = document.getElementById('login-message');
  const button = form.querySelector('button[type="submit"]');

  form.addEventListener('submit', async (event) => {
    event.preventDefault();
    if (!form.reportValidity() || button.disabled) return;
    message.hidden = true;
    button.disabled = true;
    try {
      const csrfResponse = await fetch('/api/merchant/accounts/csrf', {credentials: 'same-origin', cache: 'no-store'});
      if (!csrfResponse.ok) throw new Error('csrf unavailable');
      const csrf = await csrfResponse.json();
      if (typeof csrf.csrf_token !== 'string' || !csrf.csrf_token) throw new Error('csrf unavailable');
      const values = new FormData(form);
      const response = await fetch('/api/merchant/accounts/login', {
        method: 'POST',
        credentials: 'same-origin',
        headers: {'Content-Type': 'application/json', 'X-CSRF-Token': csrf.csrf_token},
        body: JSON.stringify({
          organization_id: values.get('organization_id').trim(),
          email: values.get('email').trim(),
          password: values.get('password'),
        }),
      });
      if (response.status === 429) {
        message.textContent = 'Too many attempts. Please wait before trying again.';
      } else if (!response.ok) {
        message.textContent = 'Sign in failed. Check your account details and try again.';
      } else {
        form.elements.password.value = '';
        window.location.assign('/merchant/market-references');
        return;
      }
    } catch (_) {
      message.textContent = 'Sign in is temporarily unavailable. Please try again.';
    }
    message.hidden = false;
    button.disabled = false;
  });
})();
