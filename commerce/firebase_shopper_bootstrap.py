"""Explicitly initialize Firebase Admin for a shopper account runtime.

This factory is not called by the deployed application; public activation also
requires the documented ingress, email, migration and security gates.
"""
import re
from uuid import uuid4

import firebase_admin
from firebase_admin import auth

from commerce.firebase_shopper_session import FirebaseShopperSessions
from commerce.shopper_identity import ShopperIdentityStore


class FirebaseShopperRuntime:
    def __init__(self, project_id, db_url, *, create_schema=True):
        if not isinstance(project_id, str) or not re.fullmatch(r'[a-z0-9][a-z0-9-]{0,62}', project_id):
            raise ValueError('Invalid Firebase project ID')
        self.store = ShopperIdentityStore(db_url, create_schema=create_schema)
        try:
            self.app = firebase_admin.initialize_app(
                options={'projectId': project_id}, name='dealpilot-shopper-' + uuid4().hex,
            )
        except Exception:
            self.store.close()
            raise
        self.sessions = FirebaseShopperSessions(self.store, auth, self.app, project_id)
        self._closed = False

    def close(self):
        if not self._closed:
            try:
                firebase_admin.delete_app(self.app)
            finally:
                self.store.close()
                self._closed = True
