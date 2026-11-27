"""One opaque __session cookie, compatible with Firebase Hosting's proxy."""
from flask.sessions import SessionInterface, SessionMixin
from werkzeug.datastructures import CallbackDict

from commerce.browser_sessions import SessionConflict


def configure_browser_sessions(app, db_url, *, create_schema=True):
    from commerce.browser_sessions import BrowserSessionStore
    store = BrowserSessionStore(db_url, app.secret_key, create_schema=create_schema)
    app.config['SESSION_COOKIE_NAME'] = '__session'
    app.config['SESSION_COOKIE_SECURE'] = True
    app.config['SESSION_COOKIE_HTTPONLY'] = True
    app.config['SESSION_COOKIE_SAMESITE'] = 'Lax'
    app.session_interface = DatabaseSessionInterface(store)
    app.extensions['browser_session_store'] = store
    from commerce.request_limits import SharedRequestLimits
    app.extensions['shared_request_limits'] = SharedRequestLimits(
        db_url, create_schema=create_schema, engine=store.engine)
    return store


class DatabaseSession(CallbackDict, SessionMixin):
    def __init__(self, data=None, *, token=None, version=None):
        def changed(_):
            self.modified = True
        super().__init__(data, changed)
        self.token = token
        self.version = version
        self.modified = False
        self.new = token is None
        self.rotated = False


class DatabaseSessionInterface(SessionInterface):
    def __init__(self, store):
        self.store = store

    def open_session(self, app, request):
        token = request.cookies.get(self.get_cookie_name(app))
        loaded = self.store.load(token)
        return DatabaseSession(loaded[0], token=token, version=loaded[1]) if loaded else DatabaseSession()

    def regenerate(self, session):
        # Persist rotation before a new authentication state is attached.
        session.token, session.version = self.store.rotate(session.token, session.version, dict(session))
        session.new = False
        session.rotated = True

    def save_session(self, app, session, response):
        response.vary.add('Cookie')
        cookie_options = dict(secure=self.get_cookie_secure(app),
                              httponly=True, samesite='Lax', path='/')
        if not session:
            if session.token:
                self.store.revoke(session.token)
            if session.modified or session.rotated:
                response.delete_cookie(self.get_cookie_name(app), **cookie_options)
            return
        if not session.modified and not session.rotated:
            return
        try:
            if session.new:
                limits = app.extensions.get('shared_request_limits')
                if limits is None or not limits.allow('browser-session-admission', 'all',
                    limit=app.config.get('SESSION_CREATIONS_PER_MINUTE', 120), window=60):
                    response.status_code = 429
                    response.set_data('{"error":"Session capacity reached. Please try again shortly."}')
                    response.content_type = 'application/json'
                    response.headers['Retry-After'] = '60'
                    response.headers['Cache-Control'] = 'no-store'
                    return
                session.token, session.version = self.store.create(dict(session))
            elif session.modified:
                session.version = self.store.save(session.token, session.version, dict(session))
        except SessionConflict:
            response.status_code = 409
            response.set_data('{"error":"Session changed. Reload and try again."}')
            response.content_type = 'application/json'
            return
        response.headers['Cache-Control'] = 'no-store'
        # Do not slide cookie expiry beyond the fixed database lifetime.
        if session.new or session.rotated:
            response.set_cookie(self.get_cookie_name(app), session.token,
                                max_age=self.store.TTL_SECONDS, **cookie_options)
