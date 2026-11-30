"""Operator-run PriceGuard scheduler; no web background thread or wallet access.

Only an explicitly authorized invocation may dispatch bounded inference. Log
hints never replace the three-leg verifier. Partial searches are retained before
billing; a potentially billed claim is never scheduled again.
"""
from dataclasses import asdict
import json
import time

from commerce.reactive_advice import ReactiveAdvice
from commerce.reactive_foreground_store import ForegroundStore
from integrations.reactive.callback_evidence import _hex, _number
from integrations.reactive.discovery import (
    DiscoveryRPC, ReadBudget, ReadBudgetExceeded, checked_logs, discover_origins,
)
from integrations.reactive.verified_loop import LogRef, LoopUnverified, _keccak

_ROLES = ('origin', 'reactive', 'destination')


class OriginHintChanged(LoopUnverified):
    """A valid canonical-block observation disagrees with the retained hint."""


def _starts(value):
    if (not isinstance(value, dict) or set(value) != set(_ROLES)
            or any(type(v) is not int or not 0 <= v < 2**63 for v in value.values())):
        raise ValueError('Exact reviewed deployment starting blocks required')
    return dict(value)


class ForegroundWorker:
    """One fenced, bounded invocation, never an automatically restarted daemon."""
    def __init__(self, service, store, *, start_blocks, readers=None,
                 seconds=900, read_limit=500, monotonic=time.monotonic, sleep=time.sleep):
        if (not isinstance(service, ReactiveAdvice) or not isinstance(store, ForegroundStore)
                or service.operations is None or store.operations is not service.operations):
            raise ValueError('Retained operating service and matching foreground store required')
        if type(seconds) is not int or not 1 <= seconds <= 900:
            raise ValueError('Foreground scheduling is limited to 900 seconds')
        if readers is not None and (not isinstance(readers, (tuple, list)) or len(readers) != 3):
            raise ValueError('Three configured testnet readers required')
        self.service, self.store = service, store
        self.starts, self.seconds, self.read_limit = _starts(start_blocks), seconds, read_limit
        # Validate limits now, before acquiring a lock or creating a transport.
        ReadBudget(limit=read_limit, seconds=seconds, clock=monotonic)
        self.readers, self.monotonic, self.sleep = readers, monotonic, sleep

    def _initial(self, row):
        return dict(version=1, policy_digest=self.service.policy.digest,
            event_digest=row['event_digest'], starts=dict(self.starts), status='pending',
            reactive={'next_block': self.starts['reactive'], 'ref': None},
            destination={'next_block': self.starts['destination'], 'ref': None})

    def _validate_progress(self, row, progress):
        if (not isinstance(progress, dict) or set(progress) != {
                'version', 'policy_digest', 'event_digest', 'starts', 'status', 'reactive', 'destination'}
                or type(progress['version']) is not int or progress['version'] != 1
                or progress['policy_digest'] != self.service.policy.digest
                or progress['event_digest'] != row['event_digest'] or progress['starts'] != self.starts
                or progress['status'] not in {'pending', 'ready', 'review', 'unavailable'}):
            raise ValueError('Retained correlation scope differs; inspection required')
        for role in ('reactive', 'destination'):
            leg = progress[role]
            if (not isinstance(leg, dict) or set(leg) != {'next_block', 'ref'}
                    or type(leg['next_block']) is not int
                    or not self.starts[role] <= leg['next_block'] < 2**63):
                raise ValueError('Retained correlation cursor differs')
            if leg['ref'] is not None:
                if not isinstance(leg['ref'], dict) or set(leg['ref']) != {'tx_hash', 'log_index'}:
                    raise ValueError('Retained correlation reference differs')
                LogRef(**leg['ref'])
        if progress['status'] == 'ready' and any(progress[r]['ref'] is None for r in ('reactive', 'destination')):
            raise ValueError('Ready correlation is missing a leg')

    def _check_origin(self, reader, event):
        """Detect stale immutable discovery hints before advancing other chains."""
        height = event['block_number']
        if type(height) is not int or height < self.starts['origin']:
            raise LoopUnverified('Origin discovery block conflicts with scope')
        block = reader.call('eth_getBlockByNumber', [hex(height), False])
        try:
            if (not isinstance(block, dict) or not isinstance(block['transactions'], list)
                    or len(block['transactions']) > 4096):
                raise ValueError('bounded block required')
            number, block_hash = _number(block['number']), _hex(block['hash'], 32)
            transactions = [_hex(tx, 32) for tx in block['transactions']]
        except (ValueError, TypeError, KeyError):
            raise LoopUnverified('Origin block observation unavailable or malformed') from None
        if (number != height or block_hash != _hex(event['block_hash'], 32)
                or _hex(event['tx_hash'], 32) not in transactions):
            raise OriginHintChanged('Origin discovery no longer canonical')

    def _advance(self, event, progress, readers):
        policy = self.service.policy
        identity = _keccak(b''.join(value.to_bytes(32, 'big') for value in (
            policy.origin.chain_id, int(_hex(event['block_hash'], 32), 16),
            int(_hex(event['tx_hash'], 32), 16), event['log_index'])))
        for index, role in ((1, 'reactive'), (2, 'destination')):
            leg = progress[role]
            if leg['ref'] is not None:
                continue
            deployment = getattr(policy, role)
            head = _number(readers[index].call('eth_blockNumber', []))
            final = head - deployment.confirmations + 1
            if final < self.starts[role]:
                continue
            cursor = leg['next_block']
            first = max(self.starts[role], cursor - 12)
            next_block = min(cursor + 88, final + 1)
            # Rescan the overlap when the chain has not advanced. Late callbacks
            # in new blocks are discovered without discarding the saved middle leg.
            last = next_block - 1
            if last < first:
                continue
            indexed = ((identity, _hex(event['tx_hash'], 32)) if role == 'reactive' else
                (identity, '0x' + '00' * 12 + policy.reactive.contract[2:]))
            logs = checked_logs(readers[index], deployment, role, first, last, indexed=indexed)
            if len(logs) > 1:
                raise LoopUnverified('Ambiguous correlated logs')
            leg['next_block'] = max(cursor, next_block)
            if logs:
                leg['ref'] = asdict(LogRef(logs[0]['transactionHash'], _number(logs[0]['logIndex'])))
        progress['status'] = ('ready' if all(progress[r]['ref'] is not None for r in ('reactive', 'destination'))
                              else 'pending')

    def _process(self, service, row, fence, readers, budget):
        grant_id = service.operating_grant_id
        revision, progress = self.store.load_progress(grant_id, row['id'], row['lease_token'], fence)
        progress = self._initial(row) if progress is None else progress
        self._validate_progress(row, progress)
        if progress['status'] == 'review':
            return 'review-required', None
        event = json.loads(row['event_json'])
        try:
            self._check_origin(readers[0], event)
        except ReadBudgetExceeded:
            return 'read-budget', None
        except OriginHintChanged:
            progress['status'] = 'review'
            self.store.save_progress(grant_id, row['id'], row['lease_token'], fence,
                                     expected_revision=revision, progress=progress)
            service.operations.append_observation(grant_id, row['id'], 'INVALIDATED',
                {'source': 'foreground', 'reason': 'origin-hint-changed'})
            return 'review-required', None
        except LoopUnverified:
            progress['status'] = 'unavailable'
            self.store.save_progress(grant_id, row['id'], row['lease_token'], fence,
                                     expected_revision=revision, progress=progress)
            service.operations.append_observation(grant_id, row['id'], 'UNAVAILABLE',
                {'source': 'foreground', 'reason': 'origin-observation-unavailable'})
            return 'rpc-unavailable', None
        try:
            self._advance(event, progress, readers)
        except ReadBudgetExceeded:
            # Retain each completed leg, but do not mislabel budget exhaustion
            # as a reorganization, invalid callback or paid outcome.
            self.store.save_progress(grant_id, row['id'], row['lease_token'], fence,
                                     expected_revision=revision, progress=progress)
            return 'read-budget', None
        except LoopUnverified:
            progress['status'] = 'unavailable'
            self.store.save_progress(grant_id, row['id'], row['lease_token'], fence,
                                     expected_revision=revision, progress=progress)
            service.operations.append_observation(grant_id, row['id'], 'UNAVAILABLE',
                {'source': 'foreground', 'reason': 'correlation-observation-unavailable'})
            return 'rpc-unavailable', None
        self.store.save_progress(grant_id, row['id'], row['lease_token'], fence,
                                 expected_revision=revision, progress=progress)
        if progress['status'] != 'ready':
            return 'pending', None
        # Each full verifier caps at24 reads and ~30sec + bounded I/O tail.
        # Reserve both passes and ample time for20sec inference/DB publication.
        if (budget.remaining < 48 or budget.deadline - self.monotonic() < 120
                or fence.expires_at - int(service.clock()) < 120):
            return 'dispatch-reserve', None
        fence.check()
        current = self.store.renew_discovery(grant_id, row['id'], row['lease_token'], fence)
        refs = (LogRef(event['tx_hash'], event['log_index']),
                LogRef(**progress['reactive']['ref']), LogRef(**progress['destination']['ref']))
        try:
            result = service.run(readers, refs, inference_authorized=True,
                discovery_lease={'id': current['id'], 'lease_token': current['lease_token']})
        except ReadBudgetExceeded:
            # Before the durable model claim, exhausting the shared budget is
            # ordinary pending work. It is not evidence of a bad transaction.
            return 'read-budget', None
        except LoopUnverified:
            # No successful verification means no model claim. Retain hints for
            # inspection; never silently change runtime pins or manufacture logs.
            progress['status'] = 'review'
            self.store.save_progress(grant_id, row['id'], row['lease_token'], fence,
                                     expected_revision=revision + 1, progress=progress)
            return 'review-required', None
        public = {name: result[name] for name in ('id', 'state', 'evidence_kind', 'model_transport')}
        return ('completed' if result['state'] == 'COMPLETED' else 'inference-review'), public

    def run(self, *, inference_authorized=False, max_ticks=90):
        if inference_authorized is not True:
            raise PermissionError('Explicit bounded foreground inference authorization required')
        if type(max_ticks) is not int or not 1 <= max_ticks <= 90:
            raise ValueError('At most90 foreground scheduling ticks allowed')
        budget = ReadBudget(limit=self.read_limit, seconds=self.seconds, clock=self.monotonic)
        raw = self.readers or tuple(DiscoveryRPC(getattr(self.service.policy, role), role) for role in _ROLES)
        readers = tuple(budget.wrap(reader) for reader in raw)
        results, ticks, reason, pending = [], 0, 'tick-limit', None
        with self.store.session(self.service.operating_grant_id, seconds=self.seconds) as fence:
            base = self.service
            service = ReactiveAdvice(base.directory, base.policy, base.grant, config=base.config,
                provider=base.provider, clock=base.clock, operations=base.operations,
                operating_grant_id=base.operating_grant_id, foreground_fence=fence)
            for _ in range(max_ticks):
                if self.monotonic() >= budget.deadline:
                    reason = 'deadline'
                    break
                if budget.remaining < 12:
                    reason = 'read-budget'
                    break
                fence.check()
                ticks += 1
                try:
                    discover_origins(service.operations, service.operating_grant_id, service.policy,
                        readers[0], start_block=self.starts['origin'], sku_hashes=set(service.grant.sku_bindings))
                    row = (self.store.renew_discovery(service.operating_grant_id,
                        pending['id'], pending['lease_token'], fence) if pending is not None
                        else service.operations.lease(service.operating_grant_id, seconds=60))
                    outcome, result = (self._process(service, row, fence, readers, budget) if row else ('pending', None))
                except ReadBudgetExceeded:
                    reason = 'read-budget'
                    break
                except PermissionError:
                    reason = 'authority-unavailable'
                    break
                except (LoopUnverified, ValueError, RuntimeError):
                    # Diagnostics deliberately exclude upstream text, provider
                    # bodies, SQL parameters, private grants and credentials.
                    reason = 'review-required'
                    break
                if result is not None:
                    results.append(result)
                pending = row if outcome == 'pending' else None
                if outcome not in {'pending', 'completed'}:
                    reason = outcome
                    break
                if len(results) >= service.grant.max_daily_calls:
                    reason = 'attempt-limit'
                    break
                if ticks < max_ticks:
                    self.sleep(min(10, max(0, budget.deadline - self.monotonic())))
        return {'reason': reason, 'ticks': ticks, 'rpc_reads': budget.calls,
                'results': results, 'funds_moved': False, 'payment_authorized': False}
