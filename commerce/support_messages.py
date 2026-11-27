"""Private shopper/merchant support with bounded reads and idempotent sends."""
import time
from uuid import uuid4

from sqlalchemy import BigInteger, Column, ForeignKey, Integer, MetaData, String, Table, Text, UniqueConstraint, func, insert, select, update
from sqlalchemy.exc import IntegrityError

from commerce.community import _text
from commerce.merchant_directory import _actor

metadata = MetaData()
conversations = Table(
    'support_conversations', metadata,
    Column('id', String(32), primary_key=True),
    Column('shopper_actor', String(64), nullable=False, index=True),
    Column('organization_id', String(64), nullable=False, index=True),
    Column('request_key', String(128), nullable=False),
    Column('product_sku', String(64)),
    Column('state', String(16), nullable=False),
    UniqueConstraint('shopper_actor', 'request_key'),
)
messages = Table(
    'support_messages', metadata,
    Column('id', Integer, primary_key=True, autoincrement=True),
    Column('conversation_id', String(32), ForeignKey(conversations.c.id), nullable=False, index=True),
    Column('actor_id', String(64), nullable=False),
    Column('client_key', String(128), nullable=False),
    Column('text', Text, nullable=False),
    Column('created_at', BigInteger, nullable=False),
    UniqueConstraint('conversation_id', 'actor_id', 'client_key'),
)
read_positions = Table(
    'support_read_positions', metadata,
    Column('conversation_id', String(32), ForeignKey(conversations.c.id), primary_key=True),
    Column('actor_id', String(64), primary_key=True),
    Column('message_id', BigInteger, nullable=False),
)
message_reports = Table(
    'support_message_reports', metadata,
    Column('id', String(32), primary_key=True),
    Column('message_id', Integer, ForeignKey(messages.c.id), nullable=False),
    Column('reporter', String(64), nullable=False),
    Column('reason', String(500), nullable=False),
    UniqueConstraint('message_id', 'reporter'),
)


class SupportMessages:
    def __init__(self, directory, *, create_schema=True):
        self.directory = directory
        self.engine = directory.engine
        if create_schema:
            metadata.create_all(self.engine)

    def _authorize(self, actor, identifier, *, write=False):
        actor = _actor(actor)
        if not isinstance(identifier, str) or len(identifier) != 32:
            raise PermissionError('Conversation unavailable')
        with self.engine.connect() as connection:
            row = connection.execute(select(conversations).where(conversations.c.id == identifier)).mappings().first()
        if row is None:
            raise PermissionError('Conversation unavailable')
        if actor != row['shopper_actor']:
            identity = self.directory.identity(actor, row['organization_id'])
            if write and identity['role'] not in {'owner', 'operator'}:
                raise PermissionError('Conversation is read-only')
        return row

    @staticmethod
    def _view(row):
        return {key: row[key] for key in ('id', 'organization_id', 'product_sku', 'state')}

    def open(self, actor, slug, key, product_sku=None):
        actor = _actor(actor)
        key = _text(key, 128)
        store = next((s for s in self.directory.stores() if s['slug'] == slug), None)
        if store is None:
            raise ValueError('Merchant unavailable')
        if product_sku is not None and not any(p.sku == product_sku for p in self.directory.published_products(slug)):
            raise ValueError('Offering unavailable')
        def prior():
            with self.engine.connect() as connection:
                return connection.execute(select(conversations).where(
                    conversations.c.shopper_actor == actor, conversations.c.request_key == key)).mappings().first()
        def validate(row):
            if row['organization_id'] != store['organization_id'] or row['product_sku'] != product_sku:
                raise ValueError('Request key reused with different conversation context')
            return self._view(row)
        existing = prior()
        if existing:
            return validate(existing)
        row = dict(id=uuid4().hex, shopper_actor=actor, organization_id=store['organization_id'],
                   request_key=key, product_sku=product_sku, state='open')
        try:
            with self.engine.begin() as connection:
                connection.execute(insert(conversations).values(**row))
        except IntegrityError:
            existing = prior()
            if existing is None:
                raise
            return validate(existing)
        return self._view(row)

    def list_for(self, actor):
        actor = _actor(actor)
        orgs = [m['organization_id'] for m in self.directory.memberships(actor)
                if m['status'] not in {'suspended', 'rejected'}]
        with self.engine.connect() as connection:
            rows = connection.execute(select(conversations).where(
                (conversations.c.shopper_actor == actor) | conversations.c.organization_id.in_(orgs))
                .order_by(conversations.c.id).limit(100)).mappings().all()
            result = []
            for row in rows:
                read = connection.execute(select(read_positions.c.message_id).where(
                    read_positions.c.conversation_id == row['id'], read_positions.c.actor_id == actor)).scalar_one_or_none() or 0
                unread = connection.execute(select(func.count()).select_from(messages).where(
                    messages.c.conversation_id == row['id'], messages.c.id > read,
                    messages.c.actor_id != actor)).scalar_one()
                result.append({**self._view(row), 'unread': unread})
        return result

    def send(self, actor, identifier, key, text):
        self._authorize(actor, identifier, write=True)
        key, text = _text(key, 128), _text(text, 4000)
        condition = (messages.c.conversation_id == identifier) & (
            messages.c.actor_id == actor) & (messages.c.client_key == key)
        def prior():
            with self.engine.connect() as connection:
                return connection.execute(select(messages).where(condition)).mappings().first()
        def view(row):
            if row['text'] != text:
                raise ValueError('Message key already used with different content')
            return {'id': row['id'], 'text': row['text'], 'created_at': row['created_at']}
        existing = prior()
        if existing:
            return view(existing)
        try:
            with self.engine.begin() as connection:
                if self.engine.dialect.name == 'sqlite':
                    connection.exec_driver_sql('BEGIN IMMEDIATE')
                # Lock the conversation against a simultaneous close on PostgreSQL.
                row = connection.execute(select(conversations).where(conversations.c.id == identifier)
                                         .with_for_update()).mappings().one()
                if row['state'] != 'open':
                    raise ValueError('Conversation closed')
                result = connection.execute(insert(messages).values(
                    conversation_id=identifier, actor_id=actor, client_key=key,
                    text=text, created_at=time.time_ns() // 1000))
                identifier_number = result.inserted_primary_key[0]
        except IntegrityError:
            existing = prior()
            if existing is None:
                raise
            return view(existing)
        return {'id': identifier_number, 'text': text}

    def messages(self, actor, identifier, after=0):
        row = self._authorize(actor, identifier)
        if type(after) is not int or after < 0:
            raise ValueError('Invalid message cursor')
        with self.engine.connect() as connection:
            query = select(messages).where(messages.c.conversation_id == identifier)
            if after:
                query = query.where(messages.c.id > after).order_by(messages.c.id).limit(50)
                rows = connection.execute(query).mappings().all()
            else:
                rows = list(reversed(connection.execute(query.order_by(messages.c.id.desc()).limit(50)).mappings().all()))
        return [{'id': m['id'], 'text': m['text'], 'created_at': m['created_at'],
                 'sender': 'shopper' if m['actor_id'] == row['shopper_actor'] else 'merchant',
                 'mine': m['actor_id'] == actor} for m in rows]

    def mark_read(self, actor, identifier, message_id):
        self._authorize(actor, identifier)
        if type(message_id) is not int or message_id < 1:
            raise ValueError('Invalid message reference')
        condition = (read_positions.c.conversation_id == identifier) & (read_positions.c.actor_id == actor)
        for _ in range(2):
            try:
                with self.engine.begin() as connection:
                    exists = connection.execute(select(messages.c.id).where(
                        messages.c.conversation_id == identifier, messages.c.id == message_id)).first()
                    if exists is None:
                        raise ValueError('Message does not belong to this conversation')
                    old = connection.execute(select(read_positions.c.message_id).where(condition)).scalar_one_or_none()
                    if old is None:
                        connection.execute(insert(read_positions).values(
                            conversation_id=identifier, actor_id=actor, message_id=message_id))
                    else:
                        connection.execute(update(read_positions).where(condition,
                            read_positions.c.message_id < message_id).values(message_id=message_id))
                return
            except IntegrityError:
                continue
        raise ValueError('Read state changed; retry')

    def close_conversation(self, actor, identifier):
        row = self._authorize(actor, identifier, write=True)
        with self.engine.begin() as connection:
            connection.execute(update(conversations).where(conversations.c.id == identifier).values(state='closed'))
            self.directory._audit(connection, actor, row['organization_id'], 'support_closed', identifier)

    def report(self, actor, identifier, message_id, reason):
        self._authorize(actor, identifier)
        if type(message_id) is not int or message_id < 1:
            raise ValueError('Invalid message reference')
        reason = _text(reason, 500)
        try:
            with self.engine.begin() as connection:
                target = connection.execute(select(messages.c.id).where(
                    messages.c.conversation_id == identifier, messages.c.id == message_id)).first()
                if target is None:
                    raise PermissionError('Message unavailable')
                connection.execute(insert(message_reports).values(id=uuid4().hex,
                    message_id=message_id, reporter=_actor(actor), reason=reason))
        except IntegrityError:
            return

    def reported_messages(self, actor):
        if not self.directory.is_platform_owner(actor):
            raise PermissionError('Moderator required')
        # Moderators can inspect only the explicitly reported message, not the
        # rest of its private conversation.
        with self.engine.connect() as connection:
            return [dict(row) for row in connection.execute(select(
                message_reports.c.id, message_reports.c.reason, messages.c.text)
                .select_from(message_reports.join(messages)).limit(100)).mappings()]
