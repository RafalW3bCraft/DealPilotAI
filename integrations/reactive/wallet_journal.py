"""Private local unsigned-wallet intent journal, not a payment/settlement ledger.

Only a trusted operator may import an offline-recompiled plan and approve a
fresh, independently reviewed read-only preflight. Neither action is exposed by
this module over HTTP. Approval does not itself prove chain state. Browser sends
are recorded UNKNOWN before prompting and never automatically replayed.
"""
from contextlib import contextmanager, closing
import hashlib
import json
import os
from pathlib import Path
from functools import lru_cache
import re
import sqlite3
import stat
import time
from dataclasses import dataclass
from weakref import WeakSet
from uuid import uuid4

from .verified_loop import _keccak

CHAINS = ('84532', '5318007', '1301')
STEPS = ('deploy-origin', 'deploy-reactive', 'deploy-callback', 'set-destination', 'fund-reactive', 'fund-callback')
SYSTEM = '0x8888888888888888888888888888888888888888'
PROXY = '0x775c9b990ade401060b78d0e98684eef8d2466c1'
MAX_UINT = 2**256 - 1
_SCHEMA = '''
CREATE TABLE wallet_schema(version INTEGER PRIMARY KEY CHECK(version=1),checksum TEXT NOT NULL);
CREATE TABLE wallet_plans(id TEXT PRIMARY KEY,actor TEXT NOT NULL,plan_hash TEXT NOT NULL UNIQUE,
 plan_json TEXT NOT NULL,preflight_json TEXT,preflight_hash TEXT,state TEXT NOT NULL
 CHECK(state IN ('PREPARED','APPROVED','LOCKED')),created_at INTEGER NOT NULL);
CREATE TABLE wallet_steps(plan_id TEXT NOT NULL REFERENCES wallet_plans(id),ordinal INTEGER NOT NULL,
 step TEXT NOT NULL,state TEXT NOT NULL CHECK(state IN ('PREPARED','UNKNOWN','SUBMITTED_UNVERIFIED','CONFIRMED','REVIEW')),
 tx_hash TEXT,reason TEXT,observation_json TEXT,PRIMARY KEY(plan_id,ordinal));
CREATE TABLE wallet_nonces(sender TEXT NOT NULL,chain_id TEXT NOT NULL,nonce TEXT NOT NULL,
 plan_id TEXT NOT NULL REFERENCES wallet_plans(id),PRIMARY KEY(sender,chain_id,nonce));
CREATE TABLE wallet_preflights(id TEXT PRIMARY KEY,plan_id TEXT NOT NULL REFERENCES wallet_plans(id),
 actor TEXT NOT NULL,report_json TEXT NOT NULL,report_hash TEXT NOT NULL,created_at INTEGER NOT NULL);
CREATE TABLE wallet_reconciliations(id TEXT PRIMARY KEY,plan_id TEXT NOT NULL REFERENCES wallet_plans(id),
 ordinal INTEGER NOT NULL,actor TEXT NOT NULL,tx_hash TEXT NOT NULL,old_state TEXT NOT NULL,
 proof_json TEXT NOT NULL,proof_hash TEXT NOT NULL,created_at INTEGER NOT NULL,UNIQUE(plan_id,ordinal));
CREATE TRIGGER wallet_plan_guard BEFORE UPDATE ON wallet_plans BEGIN
 SELECT CASE WHEN NEW.id<>OLD.id OR NEW.actor<>OLD.actor OR NEW.plan_hash<>OLD.plan_hash
 OR NEW.plan_json<>OLD.plan_json OR NEW.created_at<>OLD.created_at
 OR (OLD.state='LOCKED' AND (NEW.state<>'APPROVED'
   OR NOT EXISTS(SELECT 1 FROM wallet_preflights WHERE plan_id=OLD.id AND report_hash=NEW.preflight_hash)
   OR EXISTS(SELECT 1 FROM wallet_steps WHERE plan_id=OLD.id AND state NOT IN ('PREPARED','CONFIRMED'))))
 THEN RAISE(ABORT,'Wallet plan is retained') END;
END;
CREATE TRIGGER wallet_step_guard BEFORE UPDATE ON wallet_steps BEGIN
 SELECT CASE WHEN NEW.plan_id<>OLD.plan_id OR NEW.ordinal<>OLD.ordinal OR NEW.step<>OLD.step
 OR OLD.state='CONFIRMED'
 OR (OLD.state='REVIEW' AND (OLD.observation_json IS NOT NULL OR NEW.state NOT IN ('CONFIRMED','REVIEW')
   OR NOT EXISTS(SELECT 1 FROM wallet_reconciliations WHERE plan_id=OLD.plan_id AND ordinal=OLD.ordinal
     AND old_state=OLD.state AND tx_hash=NEW.tx_hash)))
 OR (OLD.state='PREPARED' AND NEW.state<>'UNKNOWN')
 OR (OLD.state='UNKNOWN' AND NEW.state NOT IN ('SUBMITTED_UNVERIFIED','REVIEW')
   AND NOT (NEW.state='CONFIRMED' AND EXISTS(SELECT 1 FROM wallet_reconciliations
     WHERE plan_id=OLD.plan_id AND ordinal=OLD.ordinal AND old_state=OLD.state AND tx_hash=NEW.tx_hash)))
 OR (OLD.state='SUBMITTED_UNVERIFIED' AND NEW.state NOT IN ('CONFIRMED','REVIEW'))
 OR (OLD.tx_hash IS NOT NULL AND NEW.tx_hash IS NOT OLD.tx_hash)
 THEN RAISE(ABORT,'Wallet attempt cannot be reset') END;
END;
CREATE TRIGGER wallet_plans_retain BEFORE DELETE ON wallet_plans BEGIN SELECT RAISE(ABORT,'Retained'); END;
CREATE TRIGGER wallet_steps_retain BEFORE DELETE ON wallet_steps BEGIN SELECT RAISE(ABORT,'Retained'); END;
CREATE TRIGGER wallet_nonces_retain BEFORE DELETE ON wallet_nonces BEGIN SELECT RAISE(ABORT,'Retained'); END;
CREATE TRIGGER wallet_nonces_immutable BEFORE UPDATE ON wallet_nonces BEGIN SELECT RAISE(ABORT,'Retained'); END;
CREATE TRIGGER wallet_schema_immutable BEFORE UPDATE ON wallet_schema BEGIN SELECT RAISE(ABORT,'Retained'); END;
CREATE TRIGGER wallet_schema_retain BEFORE DELETE ON wallet_schema BEGIN SELECT RAISE(ABORT,'Retained'); END;
CREATE TRIGGER wallet_preflight_immutable BEFORE UPDATE ON wallet_preflights BEGIN SELECT RAISE(ABORT,'Retained'); END;
CREATE TRIGGER wallet_preflight_retain BEFORE DELETE ON wallet_preflights BEGIN SELECT RAISE(ABORT,'Retained'); END;
CREATE TRIGGER wallet_reconciliation_immutable BEFORE UPDATE ON wallet_reconciliations BEGIN SELECT RAISE(ABORT,'Retained'); END;
CREATE TRIGGER wallet_reconciliation_retain BEFORE DELETE ON wallet_reconciliations BEGIN SELECT RAISE(ABORT,'Retained'); END;
'''


def _js_order(value):
    if isinstance(value,list):return [_js_order(item) for item in value]
    if isinstance(value,dict):
        if any(not isinstance(key,str) for key in value):raise ValueError('String JSON keys required')
        numeric=[key for key in value if re.fullmatch(r'0|[1-9][0-9]{0,9}',key) and int(key)<2**32-1]
        other=set(value)-set(numeric)
        keys=sorted(numeric,key=int)+sorted(other,key=lambda key:key.encode('utf-16-be',errors='surrogatepass'))
        return {key:_js_order(value[key]) for key in keys}
    return value


def _json(value,*,javascript_order=False):
    try:
        raw = json.dumps(_js_order(value) if javascript_order else value, ensure_ascii=False,
                         sort_keys=not javascript_order, separators=(',', ':'), allow_nan=False)
        if len(raw.encode('utf-8')) > 2_097_152:
            raise ValueError('size')
        return raw
    except (TypeError, ValueError, UnicodeError, RecursionError):
        raise ValueError('Bounded canonical wallet record required') from None


def canonical_digest(value):
    """Match planner Object.keys.sort + JSON.stringify integer-index enumeration."""
    return hashlib.sha256(_json(value,javascript_order=True).encode('utf-8')).hexdigest()


def _catalog(connection):
    return sorted(tuple(row) for row in connection.execute(
        "SELECT type,name,tbl_name,sql FROM sqlite_master WHERE name NOT LIKE 'sqlite_%'"))


@lru_cache(maxsize=1)
def _expected_catalog():
    # A throwaway schema expectation, never fallback storage for wallet state.
    with closing(sqlite3.connect(':memory:')) as conn:
        conn.executescript(_SCHEMA)
        return _catalog(conn)


def _keys(value, names):
    if not isinstance(value, dict) or set(value) != set(names):
        raise ValueError('Exact wallet fields required')


def _uint(value, minimum=0, maximum=MAX_UINT):
    if not isinstance(value, str) or not re.fullmatch(r'0|[1-9][0-9]{0,77}', value):
        raise ValueError('Canonical bounded decimal required')
    number = int(value)
    if not minimum <= number <= maximum:
        raise ValueError('Wallet integer outside bounds')
    return number


def _hex(value, count=None):
    if not isinstance(value, str) or not re.fullmatch(r'0x(?:[a-fA-F0-9]{2})+', value):
        raise ValueError('Bounded hex required')
    if (count is not None and len(value) != 2 + 2 * count) or len(value) > 524_290:
        raise ValueError('Hex length outside bounds')
    return value.lower()


def _address(value):
    address = _hex(value, 20)
    if address == '0x' + '00' * 20:
        raise ValueError('Nonzero wallet address required')
    return address


def _hash(value):
    if not isinstance(value, str) or not re.fullmatch('[a-f0-9]{64}', value):
        raise ValueError('Reviewed SHA256 required')
    return value


def _actor(value):
    if not isinstance(value, str) or not re.fullmatch('[A-Za-z0-9_-]{1,64}', value):
        raise PermissionError('Verified operator required')
    return value


def _id(value):
    if not isinstance(value, str) or not re.fullmatch('[a-f0-9]{32}', value):
        raise PermissionError('Wallet plan unavailable')
    return value


def _word(value):
    return f'{int(value,16) if isinstance(value,str) and value.startswith("0x") else int(value):064x}'


def _create_address(sender, nonce):
    raw = nonce.to_bytes((nonce.bit_length() + 7) // 8, 'big')
    item = bytes([0x80 + len(raw)]) + raw if nonce == 0 or nonce >= 128 else raw
    payload = b'\x94' + bytes.fromhex(sender[2:]) + item
    return '0x' + _keccak(bytes([0xc0 + len(payload)]) + payload)[-40:]


def validate_plan(plan, approved_plan_sha256):
    """Bind to an out-of-band reviewed digest; never certify compiler provenance."""
    _keys(plan, {'format_version','kind','actor','addresses','constructorArguments','artifact_sha256',
        'runtimes','intents','maximumCostWei','approvedMaximumCostWei','broadcast','chain_verified',
        'requirements','plan_sha256'})
    if (type(plan['format_version']) is not int or plan['format_version'] != 1
            or plan['kind'] != 'offline-unsigned-deployment-plan' or plan['broadcast'] is not False
            or plan['chain_verified'] is not False):
        raise ValueError('Offline unsigned plan required')
    raw_hash = canonical_digest({key: value for key, value in plan.items() if key != 'plan_sha256'})
    if _hash(plan['plan_sha256']) != _hash(approved_plan_sha256) or raw_hash != plan['plan_sha256']:
        raise ValueError('Plan differs from reviewed digest')
    _hash(plan['artifact_sha256'])
    sender = _address(plan['actor'])
    _keys(plan['addresses'], {'origin','reactive','callback'})
    addresses = {role: _address(address) for role,address in plan['addresses'].items()}
    _keys(plan['runtimes'], addresses)
    for runtime in plan['runtimes'].values():
        _keys(runtime, {'bytecode','runtime_hash','predicted','deployed_verified'})
        code = _hex(runtime['bytecode'])
        if (runtime['predicted'] is not True or runtime['deployed_verified'] is not False
                or _hex(runtime['runtime_hash'],32) != _keccak(bytes.fromhex(code[2:]))):
            raise ValueError('Predicted runtime integrity mismatch')
    if not isinstance(plan['intents'], list) or len(plan['intents']) != 6:
        raise ValueError('Exactly six transaction intents required')
    expected_chains = ('84532','5318007','1301','5318007','5318007','1301')
    totals = dict.fromkeys(CHAINS, 0)
    for index, tx in enumerate(plan['intents']):
        _keys(tx, {'step','chainId','nonce','from','to','data','value','gasLimit','maxFeePerGas','maxPriorityFeePerGas'})
        if tx['step'] != STEPS[index] or tx['chainId'] != expected_chains[index] or _address(tx['from']) != sender:
            raise ValueError('Wallet intent scope mismatch')
        _uint(tx['nonce'], maximum=2**64 - 2)
        _hex(tx['data'])
        value = _uint(tx['value'])
        gas = _uint(tx['gasLimit'],21000,30000000)
        fee, tip = _uint(tx['maxFeePerGas'],1), _uint(tx['maxPriorityFeePerGas'],1)
        if tip > fee or gas * fee > MAX_UINT or (index < 4 and value != 0) or (index >= 4 and value < 1):
            raise ValueError('Wallet amount or fee bounds invalid')
        totals[tx['chainId']] += value + gas * fee
        if index < 3 and tx['to'] is not None:
            raise ValueError('Direct CREATE deployment required')
    txs = plan['intents']
    if (int(txs[3]['nonce']) != int(txs[1]['nonce']) + 1
            or int(txs[4]['nonce']) != int(txs[1]['nonce']) + 2
            or int(txs[5]['nonce']) != int(txs[2]['nonce']) + 1):
        raise ValueError('Planned nonce sequence differs')
    for role,index in [('origin',0),('reactive',1),('callback',2)]:
        if addresses[role] != _create_address(sender,int(txs[index]['nonce'])):
            raise ValueError('Predicted CREATE address mismatch')
    expected_data = [
        _keccak(b'setDestination(uint256,address)')[:10] + _word(1301) + _word(addresses['callback']),
        _keccak(b'depositTo(address)')[:10] + _word(addresses['reactive']),
        _keccak(b'depositTo(address)')[:10] + _word(addresses['callback'])]
    for i,recipient in enumerate((addresses['reactive'], SYSTEM, PROXY),3):
        if _address(txs[i]['to']) != recipient or _hex(txs[i]['data']) != expected_data[i-3]:
            raise ValueError('Exact setter/funding calldata required')
    topic = _keccak(b'PriceGuardTripped(bytes32,uint256,uint256)')
    _keys(plan['constructorArguments'], addresses)
    if (not isinstance(plan['constructorArguments']['callback'],list)
            or len(plan['constructorArguments']['callback']) != 2):
        raise ValueError('Exact callback constructor arguments required')
    expected_args = {'origin': [],'reactive':['84532',plan['addresses']['origin'],topic],
                     'callback':[plan['constructorArguments']['callback'][0],plan['addresses']['reactive']]}
    if (_address(plan['constructorArguments']['callback'][0]) != PROXY or plan['constructorArguments'] != expected_args
            or not txs[1]['data'].lower().endswith(_word(84532)+_word(addresses['origin'])+_word(topic))
            or not txs[2]['data'].lower().endswith(_word(PROXY)+_word(addresses['reactive']))):
        raise ValueError('Constructor arguments differ from reviewed topology')
    _keys(plan['maximumCostWei'], CHAINS)
    _keys(plan['approvedMaximumCostWei'], CHAINS)
    for chain in CHAINS:
        if _uint(plan['maximumCostWei'][chain]) != totals[chain] or totals[chain] > _uint(plan['approvedMaximumCostWei'][chain],1):
            raise ValueError('Per-chain execution fee cap mismatch')
    if (not isinstance(plan['requirements'], list) or not 1 <= len(plan['requirements']) <= 10
            or any(not isinstance(value,str) or len(value) > 2000 for value in plan['requirements'])):
        raise ValueError('Bounded planner limitations required')
    return json.loads(_json(plan))


def wallet_transaction(intent):
    result = {name: hex(_uint(intent[source])) for name,source in (
        ('chainId','chainId'),('nonce','nonce'),('value','value'),('gas','gasLimit'),
        ('maxFeePerGas','maxFeePerGas'),('maxPriorityFeePerGas','maxPriorityFeePerGas'))}
    result.update({'from': intent['from'], 'data': intent['data']})
    if intent['to'] is not None:
        result['to'] = intent['to']
    return result


@dataclass(frozen=True,eq=False,slots=True,weakref_slot=True)
class VerifiedWalletReceipt:
    """A branded local observation, not permanent finality or merchant settlement."""
    plan_sha256: str
    step: str
    tx_hash: str
    block_hash: str
    block_number: int
    confirmations: int
    runtime_hash: str | None
    observed_at: int
    execution_fee_wei: str
    l1_data_fee_wei: str
    operator_fee_wei: str
    total_debit_wei: str


_OBSERVATIONS = WeakSet()


def verify_receipt(plan, step, tx_hash, rpc, *, clock=time.monotonic, wall_clock=time.time):
    """Internal read-only verification. RPC transport must bound hosts/bytes/time.

    The caller supplies the reviewed plan and fixed-chain bounded adapter; browser
    assertions cannot mint this observation. No route accepts a success flag.
    """
    try:
        from .callback_evidence import _number
        validate_plan(plan,plan['plan_sha256'])
        index = STEPS.index(step)
        intent = plan['intents'][index]
        tx_hash = _hex(tx_hash,32)
        deadline,calls = clock()+30,0
        def read(method,params):
            nonlocal calls
            if calls >= 10 or clock() >= deadline:
                raise ValueError('receipt read budget')
            calls += 1
            result = rpc.call(method,params)
            if clock() >= deadline:
                raise ValueError('receipt read deadline')
            return result
        if _number(read('eth_chainId',[])) != int(intent['chainId']):
            raise ValueError('wrong chain')
        tx = read('eth_getTransactionByHash',[tx_hash])
        receipt = read('eth_getTransactionReceipt',[tx_hash])
        if (not isinstance(tx,dict) or not isinstance(receipt,dict)
                or _hex(tx['hash'],32) != tx_hash or _hex(receipt['transactionHash'],32) != tx_hash
                or _number(receipt['status']) != 1 or _address(tx['from']) != _address(intent['from'])
                or _hex(tx['input']) != _hex(intent['data'])
                or _number(tx['chainId']) != int(intent['chainId'])
                or _number(tx['type']) != 2 or tx.get('blobVersionedHashes') not in (None,[])
                or any(_number(tx[field]) != int(intent[source]) for field,source in
                       [('nonce','nonce'),('value','value'),('gas','gasLimit'),
                        ('maxFeePerGas','maxFeePerGas'),('maxPriorityFeePerGas','maxPriorityFeePerGas')])
                or _number(receipt['gasUsed']) > int(intent['gasLimit'])
                or _number(receipt['effectiveGasPrice']) > int(intent['maxFeePerGas'])):
            raise ValueError('transaction scope or outcome')
        if ((intent['to'] is None and tx.get('to') is not None)
                or (intent['to'] is not None and _address(tx['to']) != _address(intent['to']))):
            raise ValueError('transaction recipient')
        height,block_hash,position = _number(receipt['blockNumber']),_hex(receipt['blockHash'],32),_number(receipt['transactionIndex'])
        if (_number(tx['blockNumber']) != height or _hex(tx['blockHash'],32) != block_hash
                or _number(tx['transactionIndex']) != position):
            raise ValueError('transaction placement')
        def canonical():
            block = read('eth_getBlockByNumber',[hex(height),False])
            if (not isinstance(block,dict) or _number(block['number']) != height
                    or _hex(block['hash'],32) != block_hash or not isinstance(block['transactions'],list)
                    or len(block['transactions']) > 10000 or position >= len(block['transactions'])
                    or _hex(block['transactions'][position],32) != tx_hash):
                raise ValueError('noncanonical receipt')
        canonical()
        confirmations = _number(read('eth_blockNumber',[]))-height+1
        if confirmations < (1 if intent['chainId']=='5318007' else 12):
            raise ValueError('receipt confirmations')
        fee_fields={'l1Fee','l1FeeScalar','l1BaseFeeScalar','l1BlobBaseFee','l1BlobBaseFeeScalar',
                    'operatorFeeScalar','operatorFeeConstant','operatorFee'}
        if any('fee' in key.lower() and key not in fee_fields for key in receipt):
            raise ValueError('unrecognized receipt fee field')
        l1_fee=operator_fee=0
        if intent['chainId'] in {'84532','1301'}:
            # OP Stack receipts expose the actual L1 fee. Operator scalars may be
            # absent when zero: query documented block-specific L1Block getters.
            # Nonzero scalar remains unsupported because Isthmus/Jovian differ.
            l1_fee=_number(receipt['l1Fee'])
            fields=('operatorFeeScalar','operatorFeeConstant')
            if any(field in receipt for field in fields) and not all(field in receipt for field in fields):
                raise ValueError('partial operator fee fields')
            if all(field in receipt for field in fields):
                scalar,constant=(_number(receipt[field]) for field in fields)
            else:
                values=[]
                for signature in ('operatorFeeScalar()','operatorFeeConstant()'):
                    raw=read('eth_call',[{'to':'0x4200000000000000000000000000000000000015',
                        'data':_keccak(signature.encode())[:10]},hex(height)])
                    values.append(int(_hex(raw,32),16))
                scalar,constant=values
            if scalar!=0 or scalar>=2**32 or constant>=2**64:
                raise ValueError('unsupported operator fee model')
            operator_fee=constant
            if 'operatorFee' in receipt and _number(receipt['operatorFee'])!=operator_fee:
                raise ValueError('inconsistent operator fee')
        elif any(_number(receipt[field])!=0 for field in fee_fields if field in receipt):
            raise ValueError('unexpected nonnative fee')
        execution_fee=_number(receipt['gasUsed'])*_number(receipt['effectiveGasPrice'])
        debit=int(intent['value'])+execution_fee+l1_fee+operator_fee
        if debit>MAX_UINT:
            raise ValueError('debit overflow')
        runtime_hash = None
        if index < 3:
            role = ('origin','reactive','callback')[index]
            if _address(receipt['contractAddress']) != _address(plan['addresses'][role]):
                raise ValueError('deployed CREATE address')
            code = _hex(read('eth_getCode',[plan['addresses'][role],hex(height)]))
            runtime_hash = _keccak(bytes.fromhex(code[2:]))
            if runtime_hash != plan['runtimes'][role]['runtime_hash']:
                raise ValueError('deployed runtime mismatch')
        elif receipt.get('contractAddress') is not None:
            raise ValueError('unexpected deployment')
        canonical()
        observed_at=int(wall_clock())
        if observed_at<0:raise ValueError('invalid observation clock')
        result = VerifiedWalletReceipt(plan['plan_sha256'],step,tx_hash,block_hash,height,confirmations,runtime_hash,
            observed_at,str(execution_fee),str(l1_fee),str(operator_fee),str(debit))
        _OBSERVATIONS.add(result)
        return result
    except Exception:
        raise ValueError('Wallet receipt remains unverified; inspect through trusted read-only tooling') from None


class WalletJournal:
    """Operator-only artifact. Passwords, seeds and signing keys never belong here."""
    def __init__(self, path, *, clock=time.time):
        path = Path(path)
        if (not path.is_absolute() or path.parent.resolve() != path.parent
                or not path.parent.is_dir() or path.is_symlink()):
            raise ValueError('Explicit private local journal path required')
        parent = path.parent.stat()
        if parent.st_uid != os.getuid() or stat.S_IMODE(parent.st_mode) & 0o077:
            raise ValueError('Journal directory must be private to its operator')
        fresh = False
        try:
            fd = os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY | os.O_NOFOLLOW, 0o600)
        except FileExistsError:
            info = path.lstat()
            if (not stat.S_ISREG(info.st_mode) or info.st_nlink != 1 or info.st_uid != os.getuid()
                    or stat.S_IMODE(info.st_mode) != 0o600):
                raise ValueError('Private regular journal file required') from None
        else:
            os.close(fd)
            fresh = True
        self.path,self.clock = path,clock
        self._identity = (path.stat().st_dev,path.stat().st_ino)
        try:
            if not fresh:
                # Never change journal mode or run DDL against an unmanaged file.
                with closing(sqlite3.connect(path.as_uri()+'?mode=ro',uri=True)) as reader:
                    saved = reader.execute('SELECT version,checksum FROM wallet_schema').fetchall()
                    if saved != [(1,canonical_digest(_SCHEMA))] or _catalog(reader) != _expected_catalog():
                        raise ValueError('Unknown wallet journal schema')
            with closing(self._connect()) as connection:
                if fresh:
                    connection.executescript(_SCHEMA)
                    connection.execute('INSERT INTO wallet_schema VALUES(1,?)',(canonical_digest(_SCHEMA),))
                else:
                    saved = connection.execute('SELECT version,checksum FROM wallet_schema').fetchall()
                    if [tuple(row) for row in saved] != [(1,canonical_digest(_SCHEMA))]:
                        raise ValueError('Unknown wallet journal schema')
        except sqlite3.Error:
            raise ValueError('Wallet journal storage unavailable or unmanaged') from None

    def _connect(self):
        info,parent = self.path.lstat(),self.path.parent.stat()
        if (self.path.is_symlink() or self.path.parent.resolve() != self.path.parent
                or not stat.S_ISREG(info.st_mode) or info.st_nlink != 1
                or info.st_uid != os.getuid() or stat.S_IMODE(info.st_mode) != 0o600
                or parent.st_uid != os.getuid() or stat.S_IMODE(parent.st_mode) & 0o077
                or (info.st_dev,info.st_ino) != self._identity):
            raise ValueError('Private wallet journal file identity or permissions changed')
        connection = sqlite3.connect(self.path,timeout=5,isolation_level=None)
        connection.row_factory = sqlite3.Row
        connection.execute('PRAGMA foreign_keys=ON')
        connection.execute('PRAGMA busy_timeout=5000')
        connection.execute('PRAGMA journal_mode=WAL')
        connection.execute('PRAGMA synchronous=FULL')
        return connection

    @contextmanager
    def _transaction(self):
        connection = self._connect()
        try:
            connection.execute('BEGIN IMMEDIATE')
            yield connection
            connection.commit()
        except sqlite3.Error:
            connection.rollback()
            raise RuntimeError('Private wallet journal unavailable') from None
        finally:
            connection.close()

    @staticmethod
    def _row(connection,actor,identifier):
        row = connection.execute('SELECT * FROM wallet_plans WHERE id=? AND actor=?',(_id(identifier),_actor(actor))).fetchone()
        if row is None:
            raise PermissionError('Wallet plan unavailable')
        plan = json.loads(row['plan_json'])
        validate_plan(plan,row['plan_hash'])
        return row,plan

    def prepare(self,actor,plan,*,approved_plan_sha256):
        """Trusted import only, after Node verifyArtifact/buildPlan and operator review."""
        actor = _actor(actor)
        plan = validate_plan(plan,approved_plan_sha256)
        identifier = uuid4().hex
        try:
            with self._transaction() as conn:
                old = conn.execute('SELECT id,actor FROM wallet_plans WHERE plan_hash=?',(plan['plan_sha256'],)).fetchone()
                if old is not None:
                    if old['actor'] != actor:
                        raise PermissionError('Wallet plan unavailable')
                    identifier = old['id']
                else:
                    conn.execute('INSERT INTO wallet_plans VALUES(?,?,?,?,NULL,NULL,?,?)',
                        (identifier,actor,plan['plan_sha256'],_json(plan),'PREPARED',int(self.clock())))
                    for index,tx in enumerate(plan['intents']):
                        conn.execute('INSERT INTO wallet_steps VALUES(?,?,?,?,NULL,NULL,NULL)',
                            (identifier,index,tx['step'],'PREPARED'))
                        conn.execute('INSERT INTO wallet_nonces VALUES(?,?,?,?)',
                            (_address(tx['from']),tx['chainId'],tx['nonce'],identifier))
        except RuntimeError:
            raise ValueError('Plan conflicts with retained wallet intent or storage') from None
        return self.get(actor,identifier)

    def get(self,actor,identifier):
        with self._transaction() as conn:
            row,plan = self._row(conn,actor,identifier)
            steps = [dict(item) for item in conn.execute('SELECT ordinal,step,state,tx_hash,reason FROM wallet_steps WHERE plan_id=? ORDER BY ordinal',(identifier,))]
            approved = row['state'] == 'APPROVED' and row['preflight_json'] is not None
            expires = None
            if approved:
                preflight = json.loads(row['preflight_json'])
                if canonical_digest(preflight) != row['preflight_hash']:
                    raise ValueError('Retained wallet preflight integrity mismatch')
                expires = preflight['expires_at']
                confirmed = [{'step':step['step'],'tx_hash':step['tx_hash']} for step in steps if step['state']=='CONFIRMED']
                approved = int(self.clock()) < expires and preflight['verified_prior_steps']==confirmed
            next_step = next((step['step'] for step in steps if step['state'] != 'CONFIRMED'),None)
            ready = approved and next_step is not None and next(step for step in steps if step['step']==next_step)['state']=='PREPARED'
            return dict(id=identifier,plan_sha256=plan['plan_sha256'],state=row['state'],plan=plan,
                steps=steps,next_step=next_step,preflight_expires_at=expires,signing_enabled=bool(ready),
                spent_wei=self._spent(conn,identifier,plan),chain_verified=False,production_ready=False)

    @staticmethod
    def _spent(conn,identifier,plan):
        totals=dict.fromkeys(CHAINS,0)
        for row in conn.execute("SELECT ordinal,observation_json FROM wallet_steps WHERE plan_id=? AND state IN ('CONFIRMED','REVIEW') AND observation_json IS NOT NULL",(identifier,)):
            observed=json.loads(row['observation_json'])
            totals[plan['intents'][row['ordinal']]['chainId']]+=_uint(observed['total_debit_wei'])
        return {chain:str(value) for chain,value in totals.items()}

    def approve_preflight(self,actor,identifier,report,*,approved_plan_sha256):
        """Internal explicit operator approval of independently obtained read-only evidence.

        This validates scope/freshness/caps, NOT authenticity of supplied evidence.
        No HTTP route accepts these assertions. Caller must perform actual trusted
        chain/source/nonce/balance/gas/proxy checks and obtain operator approval.
        Unknown L2 surcharge or incomplete source checks cannot be approved.
        """
        _keys(report,{'plan_sha256','observed_at','expires_at','evidence_sha256','manually_approved','chains','verified_prior_steps','prior_spent_wei'})
        now = int(self.clock())
        if (type(report['observed_at']) is not int or type(report['expires_at']) is not int
                or not now-60 <= report['observed_at'] <= now
                or not now < report['expires_at'] <= min(now+300,report['observed_at']+300)
                or report['manually_approved'] is not True):
            raise ValueError('Fresh explicit operator preflight approval required')
        _hash(report['evidence_sha256']); _keys(report['chains'],CHAINS)
        with self._transaction() as conn:
            row,plan = self._row(conn,actor,identifier)
            if conn.execute("SELECT 1 FROM wallet_steps WHERE plan_id=? AND state NOT IN ('PREPARED','CONFIRMED')",(identifier,)).fetchone():
                raise PermissionError('An attempted wallet plan cannot be reapproved')
            if report['plan_sha256'] != plan['plan_sha256'] or approved_plan_sha256 != plan['plan_sha256']:
                raise ValueError('Preflight belongs to another reviewed plan')
            confirmed = [dict(item) for item in conn.execute(
                "SELECT step,tx_hash FROM wallet_steps WHERE plan_id=? AND state='CONFIRMED' ORDER BY ordinal",(identifier,))]
            if report['verified_prior_steps'] != confirmed:
                raise ValueError('Fresh verification of every prior receipt/runtime required')
            spent = self._spent(conn,identifier,plan)
            if report['prior_spent_wei'] != spent:
                raise ValueError('Preflight must retain actual prior debits')
            remaining=dict.fromkeys(CHAINS,0)
            for item in conn.execute("SELECT ordinal FROM wallet_steps WHERE plan_id=? AND state='PREPARED'",(identifier,)):
                intent=plan['intents'][item['ordinal']]
                remaining[intent['chainId']]+=int(intent['value'])+int(intent['gasLimit'])*int(intent['maxFeePerGas'])
            for chain,values in report['chains'].items():
                _keys(values,{'chain_verified','eoa_verified','nonce_verified','balance_verified','gas_estimates_verified','system_proxy_verified','l2_surcharge_max_wei'})
                if any(values[key] is not True for key in values if key != 'l2_surcharge_max_wei'):
                    raise ValueError('Incomplete chain preflight')
                surcharge = _uint(values['l2_surcharge_max_wei'],0 if chain=='5318007' or remaining[chain]==0 else 1)
                if int(spent[chain])+remaining[chain]+surcharge > int(plan['approvedMaximumCostWei'][chain]):
                    raise ValueError('Surcharge-inclusive spend exceeds approved cap')
            raw = _json(report)
            conn.execute('INSERT INTO wallet_preflights VALUES(?,?,?,?,?,?)',
                         (uuid4().hex,identifier,_actor(actor),raw,canonical_digest(report),now))
            conn.execute("UPDATE wallet_plans SET state='APPROVED',preflight_json=?,preflight_hash=? WHERE id=?",
                         (raw,canonical_digest(report),identifier))

    def begin(self,actor,identifier,step):
        with self._transaction() as conn:
            row,plan = self._row(conn,actor,identifier)
            if row['state'] != 'APPROVED' or row['preflight_json'] is None:
                raise PermissionError('Reviewed fresh preflight required')
            preflight = json.loads(row['preflight_json'])
            confirmed = [dict(item) for item in conn.execute(
                "SELECT step,tx_hash FROM wallet_steps WHERE plan_id=? AND state='CONFIRMED' ORDER BY ordinal",(identifier,))]
            if (canonical_digest(preflight) != row['preflight_hash'] or int(self.clock()) >= preflight['expires_at']
                    or preflight['verified_prior_steps'] != confirmed):
                raise PermissionError('Reviewed fresh preflight required')
            pending = conn.execute("SELECT * FROM wallet_steps WHERE plan_id=? AND state<>'CONFIRMED' ORDER BY ordinal LIMIT 1",(identifier,)).fetchone()
            if pending is None or pending['step'] != step or pending['state'] != 'PREPARED':
                raise PermissionError('Previous wallet outcome requires independent review')
            conn.execute("UPDATE wallet_steps SET state='UNKNOWN' WHERE plan_id=? AND ordinal=?",(identifier,pending['ordinal']))
            return wallet_transaction(plan['intents'][pending['ordinal']])

    def report_submission(self,actor,identifier,step,tx_hash):
        tx_hash = _hex(tx_hash,32)
        if tx_hash == '0x'+'00'*32:
            raise ValueError('Nonzero transaction reference required')
        with self._transaction() as conn:
            self._row(conn,actor,identifier)
            saved = conn.execute('SELECT * FROM wallet_steps WHERE plan_id=? AND step=?',(identifier,step)).fetchone()
            if saved is None:
                raise PermissionError('Unknown wallet step')
            if saved['state']=='SUBMITTED_UNVERIFIED' and saved['tx_hash']==tx_hash:
                return
            if saved['tx_hash'] is not None and saved['tx_hash'] != tx_hash:
                raise ValueError('Conflicting transaction reference requires review')
            if saved['state'] != 'UNKNOWN':
                raise PermissionError('Wallet intent is not awaiting an outcome')
            conn.execute("UPDATE wallet_steps SET state='SUBMITTED_UNVERIFIED',tx_hash=? WHERE plan_id=? AND ordinal=?",(tx_hash,identifier,saved['ordinal']))

    def lock(self,actor,identifier,reason):
        if reason not in {'wallet-rejected','account-changed','network-changed','unknown-send','malformed-wallet-response','preflight-failed'}:
            raise ValueError('Known wallet review reason required')
        with self._transaction() as conn:
            row,_ = self._row(conn,actor,identifier)
            if row['state']=='LOCKED':
                return
            conn.execute("UPDATE wallet_steps SET state='REVIEW',reason=? WHERE plan_id=? AND state IN ('UNKNOWN','SUBMITTED_UNVERIFIED')",(reason,identifier))
            conn.execute("UPDATE wallet_plans SET state='LOCKED' WHERE id=?",(identifier,))

    def confirm_receipt(self,actor,identifier,observation):
        """Internal only. A browser hash/success object cannot unlock the next step."""
        return self._apply_receipt(actor,identifier,observation,recovery=False)

    def recover_receipt(self,actor,identifier,observation):
        """Explicit internal reconciliation of a known exact transaction, never resend.

        A fresh branded proof can resolve UNKNOWN/REVIEW without replacing a
        previously retained hash. Original ambiguity/actor/proof is audited. The
        plan stays locked until another explicit prefix/spent preflight approval.
        Absence of a transaction is never sufficient to retry an uncertain send.
        """
        return self._apply_receipt(actor,identifier,observation,recovery=True)

    def _apply_receipt(self,actor,identifier,observation,*,recovery):
        if not isinstance(observation,VerifiedWalletReceipt) or observation not in _OBSERVATIONS:
            raise ValueError('Independently verified wallet receipt required')
        now=int(self.clock())
        if not now-60<=observation.observed_at<=now:
            raise PermissionError('Fresh independent receipt observation required')
        over_budget=False
        with self._transaction() as conn:
            row,plan = self._row(conn,actor,identifier)
            saved = conn.execute('SELECT * FROM wallet_steps WHERE plan_id=? AND step=?',
                                 (identifier,observation.step)).fetchone()
            allowed={'UNKNOWN','REVIEW','SUBMITTED_UNVERIFIED'} if recovery else {'SUBMITTED_UNVERIFIED'}
            if ((row['state'] == 'LOCKED' and not recovery) or observation.plan_sha256 != plan['plan_sha256']
                    or saved is None or saved['state'] not in allowed or saved['observation_json'] is not None
                    or (saved['tx_hash'] is not None and saved['tx_hash'] != observation.tx_hash)):
                raise PermissionError('Receipt is not bound to this pending intent')
            raw = _json(dict(block_hash=observation.block_hash,block_number=observation.block_number,
                confirmations=observation.confirmations,runtime_hash=observation.runtime_hash,
                observed_at=observation.observed_at,execution_fee_wei=observation.execution_fee_wei,
                l1_data_fee_wei=observation.l1_data_fee_wei,operator_fee_wei=observation.operator_fee_wei,
                total_debit_wei=observation.total_debit_wei,
                observation_kind='canonical-read-only-receipt',permanent_finality=False))
            if recovery:
                conn.execute('INSERT INTO wallet_reconciliations VALUES(?,?,?,?,?,?,?,?,?)',
                    (uuid4().hex,identifier,saved['ordinal'],_actor(actor),observation.tx_hash,
                     saved['state'],raw,canonical_digest(json.loads(raw)),now))
            chain=plan['intents'][saved['ordinal']]['chainId']
            prior=int(self._spent(conn,identifier,plan)[chain])
            preflight=json.loads(row['preflight_json'])
            extras=0
            approved_prefix={item['step'] for item in preflight['verified_prior_steps']}
            for old in conn.execute("SELECT ordinal,step,observation_json FROM wallet_steps WHERE plan_id=? AND state='CONFIRMED'",(identifier,)):
                if old['step'] not in approved_prefix and plan['intents'][old['ordinal']]['chainId']==chain:
                    old=json.loads(old['observation_json'])
                    extras+=_uint(old['l1_data_fee_wei'])+_uint(old['operator_fee_wei'])
            over_budget=(prior+_uint(observation.total_debit_wei)>int(plan['approvedMaximumCostWei'][chain])
                or extras+_uint(observation.l1_data_fee_wei)+_uint(observation.operator_fee_wei)>
                int(preflight['chains'][chain]['l2_surcharge_max_wei']))
            if over_budget:
                conn.execute("UPDATE wallet_steps SET state='REVIEW',reason='fee-review',observation_json=?,tx_hash=? WHERE plan_id=? AND ordinal=?",
                             (raw,observation.tx_hash,identifier,saved['ordinal']))
                if row['state']!='LOCKED':conn.execute("UPDATE wallet_plans SET state='LOCKED' WHERE id=?",(identifier,))
            else:
                conn.execute("UPDATE wallet_steps SET state='CONFIRMED',observation_json=?,tx_hash=? WHERE plan_id=? AND ordinal=?",
                             (raw,observation.tx_hash,identifier,saved['ordinal']))
                if recovery and row['state']!='LOCKED':
                    conn.execute("UPDATE wallet_plans SET state='LOCKED' WHERE id=?",(identifier,))
        if over_budget:
            raise PermissionError('Observed debit exceeds reviewed estimate/budget; operator review required')
