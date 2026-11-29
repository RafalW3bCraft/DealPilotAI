# Account access and recovery

Public accounts are available on `https://ifdeal.tech/shopper/account` in limited staging.
Operator-led hosted sign-in, session read, owner access and logout passed on 75b1eb7.
Current release cb58080 changes only public legacy redirects; anonymous cookie continuity passes.
The local test page is `http://127.0.0.1:5057/shopper/account`. A fresh anonymous
request returning `401` with `authenticated:false` is expected; it is not a
password sign-in test. Use the same hostname and browser for both pages.

## User flow

1. New users enter an accessible email and a unique password of at least 12
   characters, then choose **Create account**. Do not share passwords in chat.
2. Open the newest verification link from the inbox or spam folder. If an email
   did not arrive, use **Resend verification email** with the same email and
   password. After verification, return and choose **Sign in**.
3. Existing verified users can sign in directly. They do not need another
   verification email. If the password is unknown, **Forgot password** requests
   recovery using only the email; delivery failures are reported without
   disclosing whether an account exists.
4. Sign-in succeeds only after Firebase identity verification, a CSRF-protected
   server exchange, and a separate successful read of the database-backed
   website session. Provider login alone is not website authentication.
5. Reloading the account page confirms an existing server session. Sign-out
   revokes the local website session even if the Firebase browser SDK is blocked.
   It does not revoke sessions on all other devices.

## Diagnose the exact stage

| Page message | Meaning and next action |
|---|---|
| Account service could not load | Browser SDK/network failed. Check the connection/content blocker, then reload. |
| Verify your email | Firebase sign-in succeeded but verified-email authority is absent. Resend/open newest link, then sign in again. |
| Sign-in could not be completed | Check email/password or use recovery; do not guess repeatedly. |
| Secure website session could not be created | Identity stage succeeded, but server verification/exchange failed. Operator checks credential/IAM/project, clock and safe category logs. |
| Session could not be confirmed | Exchange returned success but its cookie could not be read back. Check site cookies and same-origin hostname. Never disable Secure, HttpOnly, CSRF or revocation checks. |
| Session status unavailable | A server/network error prevented a current-state check. This is unknown, not a sign-out. Reload when service recovers. |

The server logs safe exception categories, not passwords, ID tokens, cookies or
provider response bodies. Real account sign-in must be operator-led with the
password kept in their browser. Admin lookup/custom-token impersonation does not
prove that flow.

## Latest observed facts — 2026-11-27

A read-only Firebase Admin lookup confirmed the previously requested account
exists, is enabled and has verified email/password-provider association. Default
Google credentials refresh successfully. A real Chromium load of the local
Firebase web SDK has no page errors or mobile overflow. No user password was
entered and no new verification email was sent during those checks.

During this refresh, the old local process had cached an older Jinja template while serving updated
JavaScript; that mixed build blocked initialization. This diagnosis does not establish the cause of every previously reported login failure. Restarting the isolated test
server loaded a coherent template/script and restored its ready state. After
local template/JS changes, restart this non-reloading helper:

```bash
python scripts/run_shopper_auth_demo.py --firebase-config /tmp/dealpilot-firebase-public-config.json --port 5057
```

Stop only the known helper process first. Its local temporary database is cleared
on restart; the Firebase account itself is real and is not deleted. In hosted
rollouts deploy one immutable source image, verify without traffic, then promote.
Do not hot-replace templates/static files behind a cached non-reloading process.

Registration/recovery/session browser contracts pass with provider doubles;
scoped independent review found and repaired unknown-state and loading feedback.
Email delivery was subsequently operator-reported and local server sign-in
succeeded, as recorded below. Hosted cookie forwarding and real logout/revocation
remain separate live activation evidence. See
[account activation plan](hackathon-mania/ACCOUNT_AUTH_PLAN_2026-11-26.md).


## Latest operator-led recovery result

The earlier invalid-credential failure was followed by operator-reported recovery
email delivery and completion. On 2026-11-27 at 15:07 UTC, the known local helper
recorded both POST `/api/shopper/session` and GET `/api/shopper/session` returning
200. The GET route returns 401 for anonymous clients, so this establishes a real
local Firebase-to-website session. The agent did not read or enter the password,
recovery link, or session cookie. This supersedes the earlier failed local attempt.

See [sanitized evidence](hackathon-mania/evidence/account_local_session_2026-11-27.json).
Hosted migrations, owner bootstrap and anonymous Hosting cookie forwarding now pass;
real hosted sign-in/logout and owner access also passed on 75b1eb7, corroborated
by managed request logs. See the activation evidence for exact revision limits.


## Hosted account checkpoint

The operator confirmed authenticated:true, owner-area access, and false after
sign-out. Managed logs corroborate session POST 200, GET 200, owner/moderation 200,
logout POST 200 and subsequent session GET 401 on revision 00024/source 75b1eb7.
Source cb58080/revision 00027 changes only public legacy redirects; it retains the
same account configuration, schema and secret references. Anonymous opaque-cookie
continuity across that rollout passed. No password-based sign-in was repeated on
00027, and no Admin impersonation was used.

Firebase now enforces a minimum 12-character password for new/updated passwords,
without forcing existing passwords to upgrade at sign-in. Email enumeration
protection was already enabled. The desired provider configuration is recorded in
[auth-policy.json](../deployment/firebase/auth-policy.json); it is not a Firebase
Hosting configuration or an automatically deployed authentication rule. Read and
compare current policy before any operator update; never overwrite a stricter one.
Official [provider configuration API](https://docs.cloud.google.com/identity-platform/docs/reference/rest/v2/projects/updateConfig).
