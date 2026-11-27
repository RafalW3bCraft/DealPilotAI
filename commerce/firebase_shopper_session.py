"""Firebase Admin SDK adapter; not registered in the public application.

The SDK app must be explicitly initialized for the expected Firebase project.
No browser-provided subject or email can bypass SDK token verification.
"""
from datetime import timedelta
import logging
import time

logger = logging.getLogger(__name__)

class ShopperAuthenticationError(PermissionError):
    """Authentication failed without revealing provider details."""


class FirebaseShopperSessions:
    SESSION_TTL = timedelta(hours=1)
    MAX_AUTH_AGE_SECONDS = 300

    def __init__(self, identity_store, auth_sdk, sdk_app, project_id):
        if not isinstance(project_id, str) or not project_id:
            raise ValueError('Firebase project ID required')
        self.identity_store = identity_store
        self.auth_sdk = auth_sdk
        self.sdk_app = sdk_app
        self.project_id = project_id

    def _validate_claims(self, claims, *, require_recent):
        if not isinstance(claims, dict) or claims.get('aud') != self.project_id:
            raise ShopperAuthenticationError('Authentication unavailable')
        uid = claims.get('uid')
        if (claims.get('email_verified') is not True or not isinstance(uid, str)
                or not 1 <= len(uid) <= 128 or uid.strip() != uid or not uid.isprintable()):
            raise ShopperAuthenticationError('Authentication unavailable')
        if require_recent:
            auth_time = claims.get('auth_time')
            if type(auth_time) is not int or not 0 <= time.time() - auth_time < self.MAX_AUTH_AGE_SECONDS:
                raise ShopperAuthenticationError('Authentication unavailable')
        return uid

    @staticmethod
    def _valid_token(token):
        return isinstance(token, str) and 1 <= len(token) <= 16384 and token.isascii()

    def create_session(self, id_token):
        if not self._valid_token(id_token):
            raise ShopperAuthenticationError('Authentication unavailable')
        try:
            claims = self.auth_sdk.verify_id_token(id_token, app=self.sdk_app, check_revoked=True)
            self._validate_claims(claims, require_recent=True)
            cookie = self.auth_sdk.create_session_cookie(
                id_token, expires_in=self.SESSION_TTL, app=self.sdk_app,
            )
            if isinstance(cookie, bytes):
                cookie = cookie.decode('ascii')
            if not self._valid_token(cookie):
                raise ValueError('Invalid session cookie')
            return cookie
        except Exception as exc:
            logger.warning('Shopper session creation failed; category=%s', type(exc).__name__)
            raise ShopperAuthenticationError('Authentication unavailable') from None

    def resolve_session(self, cookie):
        if not self._valid_token(cookie):
            raise ShopperAuthenticationError('Authentication unavailable')
        try:
            claims = self.auth_sdk.verify_session_cookie(cookie, app=self.sdk_app, check_revoked=True)
            uid = self._validate_claims(claims, require_recent=False)
        except Exception as exc:
            logger.warning('Shopper session verification failed; category=%s', type(exc).__name__)
            raise ShopperAuthenticationError('Authentication unavailable') from None
        return self.identity_store.resolve_verified_subject('firebase', self.project_id, uid)
