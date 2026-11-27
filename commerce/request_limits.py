"""Atomic fixed-window request limits shared by workers; no raw email or IP storage."""
import hashlib
import time

from sqlalchemy import BigInteger, Column, MetaData, String, Table, create_engine, delete, insert, select, update
from sqlalchemy.engine import make_url
from sqlalchemy.exc import IntegrityError

metadata = MetaData()
request_windows = Table(
    'request_windows', metadata,
    Column('key_hash', String(64), primary_key=True),
    Column('window_start', BigInteger, primary_key=True),
    Column('count', BigInteger, nullable=False),
    Column('expires_at', BigInteger, nullable=False, index=True),
)


class SharedRequestLimits:
    def __init__(self, db_url, *, clock=None, create_schema=True, engine=None):
        url = make_url(db_url)
        if url.get_backend_name() not in {'sqlite', 'postgresql'}:
            raise ValueError('Unsupported database')
        if url.get_backend_name() == 'sqlite' and (
            not url.database or ':memory:' in url.database or url.query.get('mode') == 'memory'
        ):
            raise ValueError('Shared limits require durable storage')
        options = {'connect_args': {'timeout': 30}} if url.get_backend_name() == 'sqlite' else {}
        if engine is not None and make_url(db_url) != engine.url:
            raise ValueError('Quota engine database must match configuration')
        self._owns_engine = engine is None
        self.engine = engine if engine is not None else create_engine(url, hide_parameters=True, **options)
        self.clock = clock or time.time
        if create_schema:
            metadata.create_all(self.engine)

    def close(self):
        if self._owns_engine:
            self.engine.dispose()

    def allow(self, operation, principal, *, limit, window):
        if (not isinstance(operation, str) or not operation or not isinstance(principal, str)
                or not principal or type(limit) is not int or limit < 1
                or type(window) is not int or window < 1):
            raise ValueError('Invalid quota policy')
        digest = hashlib.sha256((operation + '\0' + principal).encode()).hexdigest()
        start = int(self.clock()) // window * window
        condition = (request_windows.c.key_hash == digest) & (request_windows.c.window_start == start)
        for _ in range(2):
            try:
                with self.engine.begin() as connection:
                    updated = connection.execute(update(request_windows).where(
                        condition, request_windows.c.count < limit,
                    ).values(count=request_windows.c.count + 1))
                    if updated.rowcount == 1:
                        return True
                    if connection.execute(select(request_windows.c.count).where(condition)).first():
                        return False
                    connection.execute(insert(request_windows).values(
                        key_hash=digest, window_start=start, count=1, expires_at=start + window))
                    return True
            except IntegrityError:
                # Another worker inserted the same window. Retry only the update.
                continue
        return False

    def purge_expired(self):
        with self.engine.begin() as connection:
            return connection.execute(delete(request_windows).where(
                request_windows.c.expires_at <= int(self.clock()))).rowcount
