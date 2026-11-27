"""One-time guest order read grants, not a payment or checkout transfer.

The calling route must obtain the guest actor from its signed browser session,
obtain the shopper actor from a freshly verified account session, and require
explicit user consent. Never pass browser-supplied actor IDs into this service.
This service is not wired to public routes or order authorization.
"""
from sqlalchemy import Column, DateTime, ForeignKey, Integer, MetaData, String, Table, func, insert, literal, select
from sqlalchemy.exc import IntegrityError

from commerce.storage import CartQuote, CheckoutAttempt

metadata = MetaData()
claims = Table(
    'guest_order_claims', metadata,
    Column('attempt_id', Integer, ForeignKey(CheckoutAttempt.__table__.c.id), primary_key=True),
    Column('guest_actor', String(64), nullable=False),
    Column('shopper_actor', String(64), nullable=False),
    Column('created_at', DateTime, nullable=False, server_default=func.now()),
)


def _valid_actor(value):
    return isinstance(value, str) and 1 <= len(value) <= 64 and value.strip() == value and value.isprintable()


class GuestOrderClaims:
    def __init__(self, engine, *, create_schema=True):
        self.engine = engine
        if create_schema:
            claims.create(engine, checkfirst=True)

    def claim(self, attempt_id, guest_actor, shopper_actor):
        if (type(attempt_id) is not int or attempt_id < 1 or not _valid_actor(guest_actor)
                or not _valid_actor(shopper_actor) or guest_actor == shopper_actor):
            raise ValueError('Invalid claim')
        condition = claims.c.attempt_id == attempt_id
        try:
            with self.engine.begin() as connection:
                existing = connection.execute(select(claims).where(condition)).mappings().first()
                if existing:
                    if existing['guest_actor'] == guest_actor and existing['shopper_actor'] == shopper_actor:
                        return False
                    raise PermissionError('Claim unavailable')
                statement = select(literal(attempt_id), literal(guest_actor), literal(shopper_actor)).select_from(
                    CheckoutAttempt.__table__.join(CartQuote.__table__, CheckoutAttempt.cart_quote_id == CartQuote.id)
                ).where(CheckoutAttempt.id == attempt_id, CheckoutAttempt.buyer_id == guest_actor,
                        CartQuote.actor_id == guest_actor)
                result = connection.execute(insert(claims).from_select(
                    ['attempt_id', 'guest_actor', 'shopper_actor'], statement,
                ).returning(claims.c.attempt_id)).scalar_one_or_none()
                # psycopg may report rowcount=-1 for INSERT ... SELECT, even
                # when a row was inserted. Check authoritative returned data.
                if result != attempt_id:
                    raise PermissionError('Claim unavailable')
                return True
        except IntegrityError:
            with self.engine.connect() as connection:
                existing = connection.execute(select(claims).where(condition)).mappings().first()
            if existing and existing['guest_actor'] == guest_actor and existing['shopper_actor'] == shopper_actor:
                return False
            raise PermissionError('Claim unavailable') from None

    def has_access(self, attempt_id, shopper_actor):
        if type(attempt_id) is not int or attempt_id < 1 or not _valid_actor(shopper_actor):
            return False
        with self.engine.connect() as connection:
            return connection.execute(select(claims.c.attempt_id).where(
                claims.c.attempt_id == attempt_id, claims.c.shopper_actor == shopper_actor,
            )).first() is not None
