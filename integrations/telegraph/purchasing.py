"""Authorized Telegraph purchase. A 402 without a signature is not success."""

from __future__ import annotations

import base64
import hashlib
import json
import time
from decimal import Decimal
from collections.abc import Callable

from .client import TelegraphClient, decode_provider_json, parse_payment_options
from .discovery import select_offering
from .errors import (
    InvalidQuote,
    InvalidResponse,
    AttemptRequiresReview,
    AuthorizationDenied,
    PaymentRejected,
    PaymentRequired,
    ProviderTimeout,
)
from .policy import assert_within_budget, atomic_from_usdc, require_authorization, select_payment_option
from .receipts import ReceiptStore
from .schemas import Receipt
from .ledger import SpendingLedger
from .settlement import verify_settlement
from .verification import verify_price_intelligence

Signer = Callable[[dict], str]


def _idempotency_key(actor_id: str, intent: str, params: dict) -> str:
    payload = json.dumps(
        {"actor_id": actor_id, "intent": intent, "params": params},
        sort_keys=True,
        separators=(",", ":"),
    )
    return hashlib.sha256(payload.encode()).hexdigest()


def _challenge_document(response) -> dict:
    header = response.headers.get("payment-required")
    if header:
        try:
            if not isinstance(header, str) or len(header) > 16384:
                raise ValueError('Invalid challenge length')
            padded = header + "=" * (-len(header) % 4)
            decoded = decode_provider_json(base64.b64decode(padded, validate=True))
        except (ValueError, InvalidResponse) as exc:
            raise InvalidQuote("PAYMENT-REQUIRED header is not base64 JSON") from exc
        if isinstance(decoded, dict):
            return decoded
    body = response.json()
    if isinstance(body, dict):
        return body
    raise InvalidQuote("payment challenge is unreadable")


class IntelligencePurchaser:
    def __init__(
        self,
        client: TelegraphClient,
        store: ReceiptStore,
        *,
        preferred_network: str,
        allowed_networks: tuple[str, ...],
        max_spend_usdc: str,
        signer: Signer | None = None,
        ledger=None,
        chain_verifier=None,
    ):
        self.client = client
        self.store = store
        self.preferred_network = preferred_network
        self.allowed_networks = allowed_networks
        self.max_spend_atomic = min(50000, atomic_from_usdc(max_spend_usdc))
        self.signer = signer
        self.ledger = ledger or SpendingLedger(store.path)
        self.chain_verifier = chain_verifier

    def purchase(
        self,
        *,
        actor_id: str,
        intent: str,
        params: dict,
        budget_usdc: str,
        buyer_authorized: bool | None = None,
        authorization_id: str | None = None,
        workflow_id: str | None = None,
        idempotency_key: str | None = None,
        merchant_id: str | None = None,
        request_context: dict | None = None,
    ) -> Receipt:
        if buyer_authorized is False:
            require_authorization(False)
        if not all(isinstance(v,str) and 0 < len(v) <= 200 for v in
                   (authorization_id,workflow_id,idempotency_key,merchant_id)):
            raise AuthorizationDenied("Persisted authorization, workflow and idempotency key required")
        grant = self.ledger.authorization(authorization_id,actor_id,merchant_id)
        if grant['workflow'] != workflow_id or grant['intent'] != intent:
            raise AuthorizationDenied("Authorization does not permit this workflow or intent")
        digest = _idempotency_key(actor_id, intent, dict(params=params,budget=budget_usdc,
            grant=authorization_id,workflow=workflow_id,merchant=merchant_id,endpoint=self.client.base_url,
            request_context=request_context))
        existing = self.ledger.find(actor_id,merchant_id,idempotency_key,digest)
        if existing:
            saved = self.store.get(existing['id'])
            if existing['state']=='settled' and saved and saved.paid:
                return saved
            raise AttemptRequiresReview(existing["id"], "settled" if existing["state"] == "settled" else "requires_review")
        if grant['revoked'] or grant['expires'] <= time.time():
            raise AuthorizationDenied("Authorization expired or revoked")
        budget_atomic = atomic_from_usdc(budget_usdc)
        try:
            offerings = self.client.discover(intent=intent)
        except ProviderTimeout:
            raise
        offering = select_offering(offerings, intent)
        assert_within_budget(offering.min_price_atomic, budget_atomic, self.max_spend_atomic)
        try:
            challenge_response = self.client.ask(intent, params)
        except ProviderTimeout:
            raise
        if challenge_response.status != 402:
            raise PaymentRejected(
                f"expected HTTP 402 before payment, got HTTP {challenge_response.status}"
            )
        challenge = _challenge_document(challenge_response)
        option = select_payment_option(
            parse_payment_options(challenge),
            preferred_network=self.preferred_network,
            allowed_networks=self.allowed_networks,
        )
        assert_within_budget(option.amount_atomic, budget_atomic, self.max_spend_atomic)
        test_assets = {
            'eip155:11155111': '0xcc194e1a843b658526d0d5c431f670028582ae17',
            'eip155:84532': '0x036cbd53842c5426634e7929541ec2318f3dcf7e',
        }
        if option.asset.lower() != test_assets.get(option.network):
            raise InvalidQuote("Only the configured test USDC contract is permitted")
        if (option.network != grant['network'] or option.asset.lower() != grant['asset']
                or option.pay_to.lower() != grant['recipient']
                or not 0 < option.max_timeout_seconds <= 300):
            raise InvalidQuote("Payment option is outside the persisted authorization")
        expires = challenge.get('expiresAt')
        if expires is not None and (type(expires) not in (int, float, Decimal)
                or not Decimal(str(expires)).is_finite() or expires <= time.time()):
            raise InvalidQuote("Payment challenge is expired")
        if self.signer is None:
            raise PaymentRequired("payment signer is not configured", challenge)
        if self.chain_verifier is None:
            raise PaymentRejected("Independent settlement verification is required before signing")
        payer = getattr(self.signer, 'payer_address', None)
        if payer != grant['payer']:
            raise AuthorizationDenied("Signer payer does not match the authorization")
        # Forward exactly one validated requirement, retaining protocol-specific fields.
        candidates = [item for item in challenge['accepts'] if item.get('scheme')==option.scheme
            and item.get('network')==option.network and item.get('asset')==option.asset
            and item.get('payTo')==option.pay_to and str(item.get('amount'))==str(option.amount_atomic)]
        if len(candidates) != 1:
            raise InvalidQuote("Ambiguous payment requirement")
        # Never round unknown extension values or silently turn numbers into
        # strings to persist them. Only JSON-native requirements are supported
        # by this legacy exact-rail snapshot/signing adapter.
        try:
            json.dumps(candidates[0], allow_nan=False)
        except (TypeError, ValueError):
            raise InvalidQuote('Payment requirement contains unsupported numeric extensions') from None
        selected = dict(challenge, accepts=[candidates[0]])
        deadline=float(min(grant['expires'],time.time()+option.max_timeout_seconds,
                     expires if expires is not None else grant['expires']))
        snapshot=dict(network=option.network,asset=option.asset.lower(),recipient=option.pay_to.lower(),
                      payer=grant['payer'],amount=option.amount_atomic,deadline=deadline,requirement=candidates[0])
        attempt,created = self.ledger.reserve(authorization_id,actor=actor_id,merchant=merchant_id,
            workflow=workflow_id,key=idempotency_key,digest=digest,amount=option.amount_atomic,
            payment_snapshot=snapshot)
        key = attempt['id']
        if not created:
            raise PaymentRejected("Attempt already reserved; no duplicate signing")
        self.ledger.start_signing(key)
        try:
            signature = self.signer(selected)
            if not isinstance(signature,str) or not signature:
                raise PaymentRejected("payment signature was empty")
            paid_response = self.client.ask(intent,params,payment_signature=signature)
            if paid_response.status != 200:
                raise PaymentRejected("Signed request requires reconciliation")
            evidence = verify_settlement(paid_response.headers,grant,option,intent,self.chain_verifier)
            self.ledger.settle(key,evidence)
        except Exception as exc:
            self.ledger.review(key,"signed request requires reconciliation")
            raise AttemptRequiresReview(key, "requires_review") from exc
        try:
            intelligence = verify_price_intelligence(
                paid_response.json(),
                intent=intent,
                params=params,
            )
            receipt = Receipt(
                idempotency_key=key,
                workflow_id=workflow_id,
                intent=intent,
                params=dict(params),
                amount_atomic=option.amount_atomic,
                network=option.network,
                asset=option.asset,
                pay_to=option.pay_to,
                miner_id=intelligence.miner_id,
                signal_hash=intelligence.signal_hash,
                price_usd=str(intelligence.price_usd),
                paid=True,
            )
            saved = self.store.save(receipt)
            self.ledger.deliver(key)
        except Exception as exc:
            raise AttemptRequiresReview(key, "settled") from exc
        return saved
