import { initializeApp } from 'https://www.gstatic.com/firebasejs/13.4.0/firebase-app.js';
import { getAuth, setPersistence, inMemoryPersistence, createUserWithEmailAndPassword,
  signInWithEmailAndPassword, sendEmailVerification, sendPasswordResetEmail, signOut }
  from 'https://www.gstatic.com/firebasejs/13.4.0/firebase-auth.js';

const main = document.getElementById('main-content');
const message = document.getElementById('shopper-message');
const form = document.getElementById('shopper-auth-form');
const email = document.getElementById('shopper-email');
const password = document.getElementById('shopper-password');
const buttons = Array.from(form.querySelectorAll('button'));
const logout = document.getElementById('shopper-logout');
const app = initializeApp({apiKey: main.dataset.apiKey, authDomain: main.dataset.authDomain,
  projectId: main.dataset.projectId, appId: main.dataset.appId});
const auth = getAuth(app);
message.textContent = '';

async function run(work) {
  buttons.forEach(button => { button.disabled = true; });
  message.textContent = '';
  try { await setPersistence(auth, inMemoryPersistence); await work(); }
  catch (error) {
    const explanations = {
      'auth/network-request-failed': 'A network error prevented access to the account service. Check your connection and try again.',
      'auth/too-many-requests': 'Too many attempts. Please wait before trying again.',
      'auth/weak-password': 'The password does not meet the account requirements. Choose a stronger password.',
      'auth/operation-not-allowed': 'Email sign-in is not available. Contact the site owner.',
    };
    message.textContent = explanations[error && error.code] || 'Account service is unavailable or the details are invalid. Please try again.';
  }
  finally { buttons.forEach(button => { button.disabled = false; }); }
}

form.addEventListener('submit', event => {
  event.preventDefault();
  if (!form.reportValidity()) return;
  run(async () => {
    const credential = await signInWithEmailAndPassword(auth, email.value.trim(), password.value);
    try {
      if (!credential.user.emailVerified) {
        message.textContent = 'Verify your email before signing in. Check your inbox for the verification link.';
        return;
      }
      const token = await credential.user.getIdToken();
      const csrfResponse = await fetch('/api/csrf', {credentials: 'same-origin', cache: 'no-store'});
      if (!csrfResponse.ok) throw new Error('Session unavailable');
      const csrf = await csrfResponse.json();
      const response = await fetch('/api/shopper/session', {method: 'POST', credentials: 'same-origin',
        headers: {'Content-Type': 'application/json', 'X-CSRF-Token': csrf.csrf_token},
        body: JSON.stringify({id_token: token})});
      if (!response.ok) throw new Error('Session unavailable');
      password.value = '';
      const confirmation = await fetch('/api/shopper/session', {credentials: 'same-origin', cache: 'no-store'});
      if (!confirmation.ok || !(await confirmation.json()).authenticated) {
        logout.hidden = true;
        message.textContent = 'Your session could not be confirmed. Please try signing in again.';
        return;
      }
      message.textContent = 'Signed in. You can return to shopping.';
      logout.hidden = false;
    } finally { await signOut(auth); }
  });
});

logout.addEventListener('click', async () => {
  logout.disabled = true;
  try {
    const response = await fetch('/api/csrf', {credentials: 'same-origin', cache: 'no-store'});
    if (!response.ok) throw new Error('Session unavailable');
    const csrf = await response.json();
    const result = await fetch('/api/shopper/logout', {method: 'POST', credentials: 'same-origin',
      headers: {'Content-Type': 'application/json', 'X-CSRF-Token': csrf.csrf_token}, body: '{}'});
    if (!result.ok) throw new Error('Sign out failed');
    logout.hidden = true;
    message.textContent = 'Signed out on this device.';
  } catch (_) { message.textContent = 'Sign out failed. Please try again.'; }
  finally { logout.disabled = false; }
});

fetch('/api/shopper/session', {credentials: 'same-origin', cache: 'no-store'})
  .then(response => { if (response.ok) logout.hidden = false; })
  .catch(() => { /* A missing session is not an authenticated state. */ });

document.getElementById('shopper-register').addEventListener('click', () => {
  if (!form.reportValidity()) return;
  if (password.value.length < 12) {
    message.textContent = 'Choose a password with at least 12 characters.';
    password.focus();
    return;
  }
  run(async () => {
    const credential = await createUserWithEmailAndPassword(auth, email.value.trim(), password.value);
    try {
      await sendEmailVerification(credential.user);
      message.textContent = 'Account created. Check your email for a verification link, then sign in.';
    } catch (_) {
      message.textContent = 'Account created, but the verification email could not be sent. Contact support.';
    } finally { password.value = ''; await signOut(auth); }
  });
});

document.getElementById('shopper-resend').addEventListener('click', () => {
  if (!form.reportValidity()) return;
  run(async () => {
    const credential = await signInWithEmailAndPassword(auth, email.value.trim(), password.value);
    try {
      if (credential.user.emailVerified) {
        message.textContent = 'Email is already verified. You can sign in.';
      } else {
        await sendEmailVerification(credential.user);
        message.textContent = 'Verification email requested. Check your inbox.';
      }
    } finally { password.value = ''; await signOut(auth); }
  });
});

document.getElementById('shopper-reset').addEventListener('click', () => {
  if (!email.reportValidity()) return;
  run(async () => {
    try { await sendPasswordResetEmail(auth, email.value.trim()); } catch (_) { /* Avoid disclosing account existence. */ }
    message.textContent = 'If an account exists for this email, a recovery link may be sent.';
  });
});
