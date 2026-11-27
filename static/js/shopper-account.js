const main = document.getElementById('main-content');
const message = document.getElementById('shopper-message');
const form = document.getElementById('shopper-auth-form');
const email = document.getElementById('shopper-email');
const password = document.getElementById('shopper-password');
const buttons = Array.from(form.querySelectorAll('button'));
const logout = document.getElementById('shopper-logout');
const reload = document.getElementById('shopper-reload');
const sessionState = document.getElementById('shopper-session-state');
let sdk;
let auth;
let busy = false;

function controls(ready) {
  buttons.forEach(button => { button.disabled = !ready; });
}
function authenticated(value) {
  form.hidden = value;
  logout.hidden = !value;
  sessionState.textContent = value ? 'Signed in on this device' : 'Not signed in';
  sessionState.dataset.authenticated = String(value);
}
function say(text) { message.textContent = text; }
async function request(url, options = {}) {
  try {
    return await fetch(url, {...options, credentials: 'same-origin', cache: 'no-store',
      signal: AbortSignal.timeout(15000)});
  } catch (_) { throw {code: 'account/network'}; }
}
async function sessionStatus() {
  const response = await request('/api/shopper/session');
  if (response.status === 401) return false;
  if (!response.ok) throw {code: 'account/session-status'};
  const data = await response.json();
  return data.authenticated === true;
}
reload.addEventListener('click', () => window.location.reload());
controls(false);

async function initialize() {
  // An existing server session needs neither the Firebase browser SDK nor a password.
  try {
    if (await sessionStatus()) {
      authenticated(true);
      say('Signed in. You can return to shopping.');
      form.setAttribute('aria-busy', 'false');
      return;
    }
  } catch (_) {
    sessionState.textContent = 'Session status unavailable';
    say('The website could not check your session. Reload to try again. You have not been signed out.');
    reload.hidden = false;
    form.setAttribute('aria-busy', 'false');
    return;
  }
  authenticated(false);
  try {
    const [appSdk, authSdk] = await Promise.all([
      import('https://www.gstatic.com/firebasejs/13.4.0/firebase-app.js'),
      import('https://www.gstatic.com/firebasejs/13.4.0/firebase-auth.js'),
    ]);
    sdk = authSdk;
    const app = appSdk.initializeApp({apiKey: main.dataset.apiKey, authDomain: main.dataset.authDomain,
      projectId: main.dataset.projectId, appId: main.dataset.appId});
    auth = sdk.getAuth(app);
    await sdk.setPersistence(auth, sdk.inMemoryPersistence);
    say('Ready to sign in. New here? Create an account, then verify your email.');
    controls(true);
    form.setAttribute('aria-busy', 'false');
  } catch (_) {
    say('The account service could not load. Check your connection or content blocker, then reload.');
    reload.hidden = false;
    form.setAttribute('aria-busy', 'false');
  }
}

async function run(work) {
  if (busy || !sdk) return;
  busy = true;
  controls(false);
  form.setAttribute('aria-busy', 'true');
  say('Working on your request…');
  try { await work(); }
  catch (error) {
    const explanations = {
      'auth/network-request-failed': 'A network error prevented access to the account service. Check your connection and try again.',
      'auth/too-many-requests': 'Too many attempts. Please wait before trying again.',
      'auth/weak-password': 'The password does not meet the account requirements. Choose a stronger password.',
      'auth/operation-not-allowed': 'Email sign-in is not available. Contact the site owner.',
      'auth/email-already-in-use': 'Account creation could not be completed. If you registered before, sign in or use Forgot password. Use Resend verification email if needed.',
      'auth/invalid-credential': 'Sign-in could not be completed. Check your email and password, or use Forgot password.',
      'account/network': 'A network error interrupted the account request. Check your connection and try again.',
      'account/exchange': 'Your identity was accepted, but a secure website session could not be created. Please try again shortly. If it continues, contact the site owner.',
      'account/rate-limit': 'Too many sign-in attempts. Please wait a few minutes before trying again.',
      'account/session-status': 'The website could not check your session. Please try again shortly.',
    };
    message.textContent = explanations[error && error.code] || 'Account service is unavailable or the details are invalid. Please try again.';
  }
  finally { busy = false; controls(true); form.setAttribute('aria-busy', 'false'); }
}

form.addEventListener('submit', event => {
  event.preventDefault();
  if (!form.reportValidity()) return;
  run(async () => {
    const credential = await sdk.signInWithEmailAndPassword(auth, email.value.trim(), password.value);
    try {
      if (!credential.user.emailVerified) {
        message.textContent = 'Verify your email before signing in. If no link arrived, use Resend verification email below with your email and password. Check spam and open the newest link.';
        return;
      }
      const token = await credential.user.getIdToken(true);
      const csrfResponse = await request('/api/csrf');
      if (!csrfResponse.ok) throw {code: 'account/exchange'};
      const csrf = await csrfResponse.json();
      const response = await request('/api/shopper/session', {method: 'POST',
        headers: {'Content-Type': 'application/json', 'X-CSRF-Token': csrf.csrf_token},
        body: JSON.stringify({id_token: token})});
      if (!response.ok) throw {code: response.status === 429 ? 'account/rate-limit' : 'account/exchange'};
      password.value = '';
      if (!(await sessionStatus())) {
        authenticated(false);
        say('Your session could not be confirmed. Allow cookies for this site and keep using the same browser and website address, then sign in again.');
        return;
      }
      authenticated(true);
      say('Signed in. You can return to shopping.');
    } finally { await sdk.signOut(auth); }
  });
});

logout.addEventListener('click', async () => {
  logout.disabled = true;
  try {
    const response = await request('/api/csrf');
    if (!response.ok) throw new Error('Session unavailable');
    const csrf = await response.json();
    const result = await request('/api/shopper/logout', {method: 'POST',
      headers: {'Content-Type': 'application/json', 'X-CSRF-Token': csrf.csrf_token}, body: '{}'});
    if (!result.ok) throw new Error('Sign out failed');
    authenticated(false);
    say('Signed out on this device.');
    if (!sdk) { await initialize(); say('Signed out on this device. Reload the account service to sign in again.'); }
  } catch (_) { message.textContent = 'Sign out failed. Please try again.'; }
  finally { logout.disabled = false; }
});

document.getElementById('shopper-register').addEventListener('click', () => {
  if (!form.reportValidity()) return;
  if (password.value.length < 12) {
    message.textContent = 'Choose a password with at least 12 characters.';
    password.focus();
    return;
  }
  run(async () => {
    const credential = await sdk.createUserWithEmailAndPassword(auth, email.value.trim(), password.value);
    try {
      await sdk.sendEmailVerification(credential.user);
      message.textContent = 'Account created. Check your email for a verification link, then sign in.';
    } catch (_) {
      message.textContent = 'Account created, but the verification email could not be sent. Use Resend verification email with your email and password; wait before retrying if you have made several requests.';
    } finally { password.value = ''; await sdk.signOut(auth); }
  });
});

document.getElementById('shopper-resend').addEventListener('click', () => {
  if (!form.reportValidity()) return;
  run(async () => {
    const credential = await sdk.signInWithEmailAndPassword(auth, email.value.trim(), password.value);
    try {
      if (credential.user.emailVerified) {
        message.textContent = 'Email is already verified. You can sign in.';
      } else {
        await sdk.sendEmailVerification(credential.user);
        message.textContent = 'Verification email requested. Check your inbox.';
      }
    } finally { password.value = ''; await sdk.signOut(auth); }
  });
});

document.getElementById('shopper-reset').addEventListener('click', () => {
  if (!email.reportValidity()) return;
  run(async () => {
    try { await sdk.sendPasswordResetEmail(auth, email.value.trim()); }
    catch (error) {
      // Report delivery-service failures without disclosing whether an address exists.
      if (['auth/network-request-failed', 'auth/too-many-requests', 'auth/operation-not-allowed'].includes(error.code)) throw error;
    }
    message.textContent = 'If an account exists for this email, a recovery link may be sent.';
  });
});

initialize();
