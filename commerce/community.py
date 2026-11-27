"""Plain-text commerce discussions; all mutation principals are server-verified.

The supplied message-board archive informed thread/reply/report behavior. This
implementation uses account ownership rather than deletion passwords, separate
reply rows, explicit board scoping, and a platform-owner moderation audit trail.
"""
import time
from uuid import uuid4

from sqlalchemy import BigInteger, Boolean, Column, ForeignKey, MetaData, String, Table, Text, UniqueConstraint, insert, select, update
from sqlalchemy.exc import IntegrityError

from commerce.merchant_directory import _actor

metadata = MetaData()
threads = Table(
    'community_threads', metadata,
    Column('id', String(32), primary_key=True),
    Column('board', String(32), nullable=False, index=True),
    Column('author', String(64), nullable=False),
    Column('title', String(160), nullable=False),
    Column('text', Text, nullable=False),
    Column('created_at', BigInteger, nullable=False),
    Column('hidden', Boolean, nullable=False),
    Column('deleted', Boolean, nullable=False),
)
replies = Table(
    'community_replies', metadata,
    Column('id', String(32), primary_key=True),
    Column('thread_id', String(32), ForeignKey(threads.c.id), nullable=False, index=True),
    Column('author', String(64), nullable=False),
    Column('text', Text, nullable=False),
    Column('created_at', BigInteger, nullable=False),
    Column('hidden', Boolean, nullable=False),
    Column('deleted', Boolean, nullable=False),
)
reports = Table(
    'community_reports', metadata,
    Column('id', String(32), primary_key=True),
    Column('reporter', String(64), nullable=False),
    Column('target_type', String(16), nullable=False),
    Column('target_id', String(32), nullable=False),
    UniqueConstraint('reporter', 'target_type', 'target_id'),
)
BOARDS = {'buying-help': 'Buying help', 'service-questions': 'Service questions',
          'merchant-updates': 'Merchant updates'}


def _text(value, maximum):
    if not isinstance(value, str) or not 1 <= len(value.strip()) <= maximum or '\x00' in value:
        raise ValueError('Invalid text')
    return value.strip()


class Community:
    def __init__(self, directory, *, create_schema=True):
        self.directory = directory
        self.engine = directory.engine
        if create_schema:
            metadata.create_all(self.engine)

    @staticmethod
    def _board(board):
        if board not in BOARDS:
            raise ValueError('Unknown board')

    @staticmethod
    def _public(row):
        data = {key: value for key, value in row.items() if key not in {'author', 'hidden', 'deleted'}}
        if row['deleted']:
            data['text'] = '[deleted]'
        return data

    def _target(self, kind, identifier):
        table = threads if kind == 'thread' else replies if kind == 'reply' else None
        if table is None or not isinstance(identifier, str) or len(identifier) != 32:
            raise ValueError('Invalid discussion reference')
        with self.engine.connect() as connection:
            row = connection.execute(select(table).where(table.c.id == identifier)).mappings().first()
        if row is None:
            raise PermissionError('Discussion unavailable')
        return table, row

    def create_thread(self, actor, board, title, text):
        self._board(board)
        row = dict(id=uuid4().hex, author=_actor(actor), board=board,
                   title=_text(title, 160), text=_text(text, 2000),
                   created_at=time.time_ns() // 1000, hidden=False, deleted=False)
        with self.engine.begin() as connection:
            connection.execute(insert(threads).values(**row))
        return self._public(row)

    def threads(self, board, page=1):
        self._board(board)
        if type(page) is not int or not 1 <= page <= 1000:
            raise ValueError('Invalid page')
        with self.engine.connect() as connection:
            rows = connection.execute(select(threads).where(threads.c.board == board, threads.c.hidden.is_(False))
                .order_by(threads.c.created_at.desc(), threads.c.id).offset((page - 1) * 20).limit(20)).mappings().all()
        return [self._public(row) for row in rows]

    def thread(self, board, identifier, page=1):
        self._board(board)
        _, row = self._target('thread', identifier)
        if row['board'] != board or row['hidden']:
            raise PermissionError('Discussion unavailable')
        if type(page) is not int or not 1 <= page <= 1000:
            raise ValueError('Invalid page')
        with self.engine.connect() as connection:
            rows = connection.execute(select(replies).where(replies.c.thread_id == identifier,
                replies.c.hidden.is_(False)).order_by(replies.c.created_at, replies.c.id)
                .offset((page - 1) * 20).limit(20)).mappings().all()
        return {**self._public(row), 'replies': [self._public(reply) for reply in rows]}

    def reply(self, actor, board, identifier, text):
        self.thread(board, identifier)
        row = dict(id=uuid4().hex, thread_id=identifier, author=_actor(actor), text=_text(text, 2000),
                   created_at=time.time_ns() // 1000, hidden=False, deleted=False)
        with self.engine.begin() as connection:
            connection.execute(insert(replies).values(**row))
        return self._public(row)

    def delete(self, actor, kind, identifier):
        table, row = self._target(kind, identifier)
        if row['author'] != _actor(actor):
            raise PermissionError('Only the author can delete this post')
        with self.engine.begin() as connection:
            connection.execute(update(table).where(table.c.id == identifier).values(text='[deleted]', deleted=True))
            self.directory._audit(connection, actor, None, 'community_author_delete', identifier)

    def owns(self, actor, kind, identifier):
        _, row = self._target(kind, identifier)
        return actor is not None and row['author'] == actor

    def report(self, actor, kind, identifier):
        _, row = self._target(kind, identifier)
        if row['hidden']:
            raise PermissionError('Discussion unavailable')
        try:
            with self.engine.begin() as connection:
                connection.execute(insert(reports).values(id=uuid4().hex, reporter=_actor(actor),
                                                          target_type=kind, target_id=identifier))
        except IntegrityError:
            return

    def reports(self, actor):
        if not self.directory.is_platform_owner(actor):
            raise PermissionError('Moderator required')
        with self.engine.connect() as connection:
            rows = [dict(row) for row in connection.execute(select(reports).limit(100)).mappings()]
        for row in rows:
            _, target = self._target(row['target_type'], row['target_id'])
            row.update(text=target['text'], hidden=target['hidden'])
        return rows

    def moderate(self, actor, kind, identifier, hidden, reason):
        if not self.directory.is_platform_owner(actor):
            raise PermissionError('Moderator required')
        if type(hidden) is not bool:
            raise ValueError('Invalid moderation action')
        reason = _text(reason, 500)
        table, _ = self._target(kind, identifier)
        with self.engine.begin() as connection:
            connection.execute(update(table).where(table.c.id == identifier).values(hidden=hidden))
            self.directory._audit(connection, actor, None,
                'community_hide' if hidden else 'community_restore', identifier + ': ' + reason[:450])
