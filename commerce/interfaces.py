"""Narrow provider boundaries. Financial evidence stays provider-specific."""
from dataclasses import dataclass
from enum import Enum
from typing import Mapping, Protocol


class PaymentStatus(str,Enum):
    PENDING='pending'
    REQUIRES_REVIEW='requires_review'
    SETTLED='settled'
    FAILED='failed'


@dataclass(frozen=True)
class PaymentObservation:
    provider: str
    provider_id: str
    status: PaymentStatus
    evidence: Mapping[str,object]
    finality: str


class SettlementVerifier(Protocol):
    def __call__(self, settlement: dict[str, object], consumption: dict[str, object], grant: dict[str, object], option: object) -> dict[str, object]: ...


class IntelligenceProvider(Protocol):
    def ask(self, intent: str, params: dict[str, object], payment_signature: str | None = None) -> object: ...


class PaymentGateway(Protocol):
    def get_order(self, order_id: str) -> dict[str, object]: ...


class AgentPolicyEngine(Protocol):
    def require_role(self, token: str, organization_id: str, roles: set[str]) -> dict[str, object]: ...


class CommerceEventProcessor(Protocol):
    def claim_event(self, provider_event_id: str) -> bool: ...
