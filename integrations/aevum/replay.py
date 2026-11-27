"""Additive replay guards for QDay invoice tables in one SQLite database.

This cannot coordinate independent database files. Both adapters must use the
same authoritative file before any deployment; no payment is established here.
"""
import sqlite3

from .errors import PaymentUnverified


TABLES = ('aevum_invoices', 'bound_invoices')
CROSS_STORE_CONFLICT = 'Transaction is already claimed by another invoice store'


def _retain_rows(connection, table, identity, columns):
    """Identifiers are internal constants, never database/provider/user input."""
    connection.execute(f'''
        CREATE UNIQUE INDEX IF NOT EXISTS aevum_replay_{table}_hash
        ON {table}(lower(tx_hash)) WHERE tx_hash IS NOT NULL
    ''')
    changed = ' OR '.join(f'NEW.{column} IS NOT OLD.{column}' for column in ('rowid', *columns))
    connection.execute(f'''
        CREATE TRIGGER IF NOT EXISTS aevum_replay_{table}_immutable
        BEFORE UPDATE ON {table}
        WHEN OLD.tx_hash IS NOT NULL AND ({changed})
        BEGIN
            SELECT RAISE(ABORT, 'Retained transaction binding is immutable');
        END
    ''')
    connection.execute(f'''
        CREATE TRIGGER IF NOT EXISTS aevum_replay_{table}_retain
        BEFORE DELETE ON {table} WHEN OLD.tx_hash IS NOT NULL
        BEGIN
            SELECT RAISE(ABORT, 'Retained transaction binding cannot be deleted');
        END
    ''')
    # REPLACE's implicit delete need not fire DELETE triggers on old SQLite
    # connections. Prevent collisions before either form can delete a victim.
    for operation, suffix in (('INSERT', 'replace_insert'), ('UPDATE', 'replace_update')):
        different = 'existing.rowid != OLD.rowid AND' if operation == 'UPDATE' else ''
        connection.execute(f'''
            CREATE TRIGGER IF NOT EXISTS aevum_replay_{table}_{suffix}
            BEFORE {operation} ON {table}
            WHEN EXISTS (SELECT 1 FROM {table} AS existing WHERE {different} (
                existing.{identity} = NEW.{identity} OR existing.rowid = NEW.rowid
                OR (NEW.tx_hash IS NOT NULL AND lower(existing.tx_hash) = lower(NEW.tx_hash))
            ))
            BEGIN
                SELECT RAISE(ABORT, 'Retained invoice or evidence cannot be replaced');
            END
        ''')


def install_replay_guards(connection):
    """Serialize schema upgrade, validate retained claims, never rewrite history.

    Called during adapter initialization, before it can accept observations.
    All interpolated identifiers below come from the fixed TABLES tuple.
    """
    if connection.in_transaction:
        raise PaymentUnverified('Replay schema initialization requires its own transaction')
    connection.execute('BEGIN IMMEDIATE')
    try:
        present = {row[0].lower() for row in connection.execute(
            "SELECT name FROM sqlite_master WHERE type='table' AND lower(name) IN (?,?)", TABLES)}
        if present == set(TABLES):
            conflict = connection.execute('''
                SELECT lower(tx_hash) FROM (
                    SELECT tx_hash FROM aevum_invoices WHERE tx_hash IS NOT NULL
                    UNION ALL
                    SELECT tx_hash FROM bound_invoices WHERE tx_hash IS NOT NULL
                ) GROUP BY lower(tx_hash) HAVING count(*) > 1 LIMIT 1
            ''').fetchone()
            if conflict is not None:
                raise PaymentUnverified('Historical transaction claims conflict; manual review required')
        for table in TABLES:
            if table not in present:
                continue
            if table == 'aevum_invoices':
                _retain_rows(connection, table, 'invoice_id',
                             ('invoice_id', 'merchant', 'amount_atomic', 'status', 'tx_hash'))
            else:
                _retain_rows(connection, table, 'id', ('id', 'merchant', 'payer', 'actor', 'amount',
                             'chain', 'created_at', 'expires_at', 'status', 'tx_hash'))
            other = TABLES[1] if table == TABLES[0] else TABLES[0]
            if other not in present:
                continue
            for operation, suffix in (('INSERT', 'insert'), ('UPDATE OF tx_hash', 'update')):
                connection.execute(f'''
                    CREATE TRIGGER IF NOT EXISTS aevum_replay_{table}_{suffix}
                    BEFORE {operation} ON {table}
                    WHEN NEW.tx_hash IS NOT NULL AND EXISTS (
                        SELECT 1 FROM {other} WHERE lower(tx_hash) = lower(NEW.tx_hash)
                    )
                    BEGIN
                        SELECT RAISE(ABORT, '{CROSS_STORE_CONFLICT}');
                    END
                ''')
        if connection.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND lower(name)=?",
                              ('bound_invoice_evidence',)).fetchone():
            _retain_rows(connection, 'bound_invoice_evidence', 'invoice_id',
                         ('invoice_id', 'tx_hash', 'evidence_json', 'evidence_sha256'))
        connection.commit()
    except (sqlite3.Error, PaymentUnverified) as exc:
        connection.rollback()
        raise PaymentUnverified('Replay schema or historical claims require manual review') from exc
