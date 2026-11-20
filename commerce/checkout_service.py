"""Checkout state machine with idempotency and PayPal capture verification.

The gateway is injected (any object with create_order/get_order/capture_order)
— unit tests fake it; production wires paypal_checkout.PayPalClient.
"""

from __future__ import annotations

import hashlib
import logging
import uuid
from datetime import UTC, datetime, timedelta
from decimal import Decimal
from urllib.parse import urlparse

from .cart_service import CartService
from .exceptions import (
    AmbiguousCheckoutError,
    AmountMismatch,
    CheckoutError,
    DuplicateCapture,
    DuplicateRequest,
    ForbiddenBuyer,
    InvalidStateTransition,
    NotApproved,
    QuoteExpired,
)
from .policy import assert_checkout_allowed
from .schemas import format_money, to_decimal
from .storage import CommerceStorage
from paypal_checkout.errors import (
    PayPalAmbiguousError,
    PayPalApiError,
    PayPalAuthError,
    PayPalTimeoutError,
)

logger = logging.getLogger(__name__)

# -- states ---------------------------------------------------------------

ORDER_CREATED = "ORDER_CREATED"
AWAITING_BUYER_APPROVAL = "AWAITING_BUYER_APPROVAL"
APPROVED = "APPROVED"
CAPTURE_PENDING = "CAPTURE_PENDING"
PAID = "PAID"
FAILED = "FAILED"
CANCELED = "CANCELED"
REQUIRES_REVIEW = "REQUIRES_REVIEW"

ALLOWED: dict[str, tuple[str, ...]] = {
    ORDER_CREATED: (AWAITING_BUYER_APPROVAL, FAILED, CANCELED, REQUIRES_REVIEW),
    AWAITING_BUYER_APPROVAL: (APPROVED, CAPTURE_PENDING, FAILED, CANCELED, REQUIRES_REVIEW),
    APPROVED: (CAPTURE_PENDING, FAILED, CANCELED, REQUIRES_REVIEW),
    CAPTURE_PENDING: (PAID, FAILED, REQUIRES_REVIEW),
    PAID: (),
    FAILED: (),
    CANCELED: (),
    REQUIRES_REVIEW: (AWAITING_BUYER_APPROVAL, CAPTURE_PENDING, PAID, FAILED, CANCELED),
}

# Capture is allowed until quote expiry plus this grace window.
CAPTURE_GRACE = timedelta(minutes=15)
CAPTURE_OWNERSHIP_TTL = timedelta(minutes=2)

TERMINAL = (FAILED, CANCELED)


def _utcnow() -> datetime:
    return datetime.now(UTC)


def _is_ambiguous_gateway_error(exc: Exception) -> bool:
    return isinstance(
        exc,
        (GatewayTimeout, TimeoutError, PayPalTimeoutError, PayPalAmbiguousError),
    ) or (
        isinstance(exc, PayPalApiError)
        and (exc.status_code is None or exc.status_code >= 500)
    )


class GatewayTimeout(Exception):
    """Tests/fakes raise this to simulate an ambiguous gateway timeout."""


class CheckoutService:
    def __init__(
        self,
        storage: CommerceStorage,
        cart_service: CartService,
        gateway,
        config,
        clock=_utcnow,
    ):
        assert_checkout_allowed(config)
        self.storage = storage
        self.cart_service = cart_service
        self.gateway = gateway
        self.config = config
        self.clock = clock

    # -- helpers ----------------------------------------------------------

    @staticmethod
    def _request_id(quote_id: str, buyer_id: str) -> str:
        return hashlib.sha256(f"{quote_id}:{buyer_id}".encode()).hexdigest()

    def _transition(self, attempt_id: int, current: str, new: str) -> None:
        if new not in ALLOWED.get(current, ()):
            raise InvalidStateTransition(f"{current} -> {new} not allowed")
        self.storage.require_transition(attempt_id, new, (current,))

    @staticmethod
    def _trusted_paypal_approval_url(href: str | None) -> bool:
        if not href:
            return False
        try:
            parsed = urlparse(href)
        except Exception:
            return False
        if parsed.scheme != "https":
            return False
        host = (parsed.hostname or "").lower()
        if not host:
            return False
        return (
            host == "paypal.com"
            or host.endswith(".paypal.com")
            or host == "paypal.test"
            or host.endswith(".paypal.test")
        )

    @staticmethod
    def _approve_url(order: dict) -> str | None:
        for link in order.get("links", []) or []:
            if link.get("rel") not in {"approve", "payer-action"}:
                continue
            href = link.get("href")
            if not CheckoutService._trusted_paypal_approval_url(href):
                continue
            return href
        return None

    @staticmethod
    def _order_amount(order: dict) -> tuple[str, str]:
        units = order.get("purchase_units") or []
        amount = (units[0].get("amount") or {}) if units else {}
        return str(amount.get("value", "")), str(amount.get("currency_code", ""))

    @staticmethod
    def _captures_from_order(order: dict) -> list[dict]:
        out: list[dict] = []
        for unit in order.get("purchase_units") or []:
            payments = unit.get("payments") or {}
            for cap in payments.get("captures") or []:
                out.append(cap)
        return out

    def _existing_attempt_result(self, existing) -> dict:
        result = {
            "attempt_id": existing.id,
            "paypal_order_id": existing.paypal_order_id,
            "approve_url": None,
            "status": existing.status,
        }
        if existing.status == PAID or existing.status in TERMINAL:
            return result
        if not existing.paypal_order_id:
            result["approval_recovery_pending"] = True
            return result
        try:
            order = self.gateway.get_order(existing.paypal_order_id)
        except Exception as exc:
            logger.warning(
                "checkout approval recovery deferred attempt=%s error=%s",
                existing.id,
                type(exc).__name__,
            )
            result["approval_recovery_pending"] = True
            return result

        if order.get("id") != existing.paypal_order_id:
            self.storage.set_attempt_status(
                existing.id,
                REQUIRES_REVIEW,
                (
                    ORDER_CREATED,
                    AWAITING_BUYER_APPROVAL,
                    APPROVED,
                    CAPTURE_PENDING,
                    REQUIRES_REVIEW,
                ),
            )
            result["status"] = REQUIRES_REVIEW
            result["approval_recovery_pending"] = True
            return result

        if existing.status in (CAPTURE_PENDING, REQUIRES_REVIEW) or (
            order.get("status") == "COMPLETED"
            or self._captures_from_order(order)
        ):
            try:
                self.reconcile(existing.id)
            except Exception as exc:
                logger.warning(
                    "checkout replay reconciliation deferred attempt=%s error=%s",
                    existing.id,
                    type(exc).__name__,
                )
            refreshed = self.storage.get_attempt(attempt_id=existing.id)
            if refreshed is not None:
                result["status"] = refreshed.status
            if result["status"] in (PAID, FAILED, CANCELED, REQUIRES_REVIEW):
                result["approval_recovery_pending"] = result["status"] != PAID
                return result

        if order.get("status") in {"CREATED", "APPROVED", "PAYER_ACTION_REQUIRED"}:
            result["approve_url"] = self._approve_url(order)
        result["approval_recovery_pending"] = result["approve_url"] is None
        return result

    # -- start_checkout ---------------------------------------------------

    def start_checkout(self, actor_id: str, quote_id: str, buyer_id: str) -> dict:
        assert_checkout_allowed(self.config)
        # Ownership is checked before revealing a replay, even after payment/expiry.
        quote_row = self.storage.get_quote(quote_id)
        from .exceptions import QuoteNotFound
        if quote_row is None or quote_row.actor_id != actor_id:
            raise QuoteNotFound(quote_id)
        request_id = self._request_id(quote_id, buyer_id)
        existing = self.storage.get_attempt(request_id=request_id)
        if existing is not None:
            return self._existing_attempt_result(existing)

        quote = self.cart_service.validate_quote(quote_id, actor_id=actor_id)
        self.cart_service.refresh_check(quote_id, actor_id=actor_id)

        quote_row = self.storage.get_quote(quote_id)
        try:
            attempt = self.storage.create_checkout_attempt(
                cart_quote_id=quote_row.id,
                buyer_id=buyer_id,
                request_id=request_id,
                status=ORDER_CREATED,
                stock_snapshot={line.sku:self.cart_service.catalog.get_product(line.sku).stock for line in quote.items},
            )
        except DuplicateRequest:
            # Another worker won the unique idempotency-key race.
            existing = self.storage.get_attempt(request_id=request_id)
            if existing is None:
                raise
            return self._existing_attempt_result(existing)

        purchase_units = [
            {
                "reference_id": quote_id,
                "custom_id": str(attempt.id),
                "amount": {
                    "currency_code": quote.currency,
                    "value": format_money(quote.total),
                },
            }
        ]
        try:
            from config import validate_app_base_url
            base = validate_app_base_url(getattr(self.config, 'APP_BASE_URL', 'http://127.0.0.1:5000'))
            order = self.gateway.create_order(
                intent="CAPTURE",
                purchase_units=purchase_units,
                request_id=request_id,
                experience_context={
                    'return_url': base + '/paypal/return',
                    'cancel_url': base + '/paypal/cancel',
                    'user_action': 'PAY_NOW',
                    'shipping_preference': 'NO_SHIPPING',
                },
            )
        except Exception as exc:
            if not _is_ambiguous_gateway_error(exc):
                self._transition(attempt.id, ORDER_CREATED, FAILED)
                raise CheckoutError(
                    f"gateway create_order failed: {type(exc).__name__}"
                ) from exc
            # Outcome unknown — the order may exist remotely.
            self._transition(attempt.id, ORDER_CREATED, REQUIRES_REVIEW)
            raise AmbiguousCheckoutError(
                f"create_order outcome unknown for attempt {attempt.id}: "
                f"{type(exc).__name__}"
            ) from exc

        paypal_order_id = order.get("id")
        if not paypal_order_id:
            self._transition(attempt.id, ORDER_CREATED, REQUIRES_REVIEW)
            raise AmbiguousCheckoutError(
                f"create_order returned no order id for attempt {attempt.id}"
            )
        self.storage.attach_paypal_order(attempt.id, paypal_order_id)
        self._transition(attempt.id, ORDER_CREATED, AWAITING_BUYER_APPROVAL)
        approve_url = self._approve_url(order)
        return {
            "attempt_id": attempt.id,
            "paypal_order_id": paypal_order_id,
            "approve_url": approve_url,
            "status": AWAITING_BUYER_APPROVAL,
            "approval_recovery_pending": approve_url is None,
        }

    # -- capture_after_approval ---------------------------------------------

    def capture_after_approval(
        self, actor_id: str, attempt_id: int, buyer_id: str
    ) -> dict:
        attempt = self.storage.get_attempt(attempt_id=attempt_id)
        if attempt is None:
            raise CheckoutError(f"unknown attempt {attempt_id}")
        quote_row = self.storage.get_quote_by_pk(attempt.cart_quote_id)
        if attempt.buyer_id != buyer_id or quote_row is None or quote_row.actor_id != actor_id:
            raise ForbiddenBuyer("actor or buyer does not own this checkout")
        if attempt.status == PAID:
            return {"attempt_id": attempt_id, "status": PAID}
        if attempt.status in TERMINAL:
            raise CheckoutError(f"attempt {attempt_id} is {attempt.status}")
        if attempt.status in (CAPTURE_PENDING, REQUIRES_REVIEW):
            self.reconcile(attempt_id)
            attempt = self.storage.get_attempt(attempt_id=attempt_id)
            if attempt.status == PAID:
                return {"attempt_id": attempt_id, "status": PAID}
            if attempt.status not in (AWAITING_BUYER_APPROVAL, APPROVED):
                return {"attempt_id": attempt_id, "status": attempt.status}

        quote_row = self.storage.get_quote_by_pk(attempt.cart_quote_id)
        quote = self.storage.quote_to_data(quote_row)
        now = self.clock()
        if now > quote.expires_at + CAPTURE_GRACE:
            raise QuoteExpired(
                f"quote {quote.quote_id} expired beyond capture grace"
            )

        try:
            order = self.gateway.get_order(attempt.paypal_order_id)
        except Exception as exc:
            review_sources = (
                ORDER_CREATED,
                AWAITING_BUYER_APPROVAL,
                APPROVED,
                REQUIRES_REVIEW,
            )
            if not _is_ambiguous_gateway_error(exc):
                if isinstance(exc, PayPalAuthError):
                    self.storage.set_attempt_status(
                        attempt_id, REQUIRES_REVIEW, review_sources
                    )
                    raise CheckoutError(
                        "PayPal authentication failed during order lookup"
                    ) from exc
                raise CheckoutError(
                    f"PayPal order lookup failed: {type(exc).__name__}"
                ) from exc
            self.storage.set_attempt_status(
                attempt_id, REQUIRES_REVIEW, review_sources
            )
            raise AmbiguousCheckoutError(
                f"get_order outcome unknown for attempt {attempt_id}: "
                f"{type(exc).__name__}"
            ) from exc

        if order.get("id") != attempt.paypal_order_id:
            self.storage.set_attempt_status(
                attempt_id,
                REQUIRES_REVIEW,
                (
                    ORDER_CREATED,
                    AWAITING_BUYER_APPROVAL,
                    APPROVED,
                    REQUIRES_REVIEW,
                ),
            )
            raise CheckoutError("PayPal order identity did not match checkout attempt")
        if order.get("status") != "APPROVED":
            raise NotApproved(
                f"order {attempt.paypal_order_id} status is "
                f"{order.get('status')!r}, need 'APPROVED'"
            )

        # Amount/currency must match the quote snapshot EXACTLY.
        value, currency = self._order_amount(order)
        expected = format_money(quote.total)
        if value != expected or currency != quote.currency:
            self.storage.set_attempt_status(
                attempt_id,
                REQUIRES_REVIEW,
                (AWAITING_BUYER_APPROVAL, APPROVED, REQUIRES_REVIEW),
            )
            raise AmountMismatch(
                f"order amount {value} {currency} != quote {expected} {quote.currency}"
            )

        # Single-flight: only one worker may flip into CAPTURE_PENDING.
        capture_request_id = attempt.capture_request_id or str(uuid.uuid4())
        moved = self.storage.set_attempt_status(
            attempt_id,
            CAPTURE_PENDING,
            (AWAITING_BUYER_APPROVAL, APPROVED),
            capture_request_id=capture_request_id,
        )
        if not moved:
            current = self.storage.get_attempt(attempt_id=attempt_id)
            return {"attempt_id": attempt_id, "status": current.status}

        attempt = self.storage.get_attempt(attempt_id=attempt_id)
        capture_request_id = attempt.capture_request_id
        try:
            response = self.gateway.capture_order(
                attempt.paypal_order_id, request_id=capture_request_id
            )
        except Exception as exc:
            if not _is_ambiguous_gateway_error(exc):
                if isinstance(exc, PayPalAuthError):
                    self.storage.set_attempt_status(
                        attempt_id, REQUIRES_REVIEW, (CAPTURE_PENDING,)
                    )
                    raise CheckoutError(
                        "PayPal authentication failed during capture"
                    ) from exc
                self.storage.set_attempt_status(
                    attempt_id, FAILED, (CAPTURE_PENDING,)
                )
                raise CheckoutError(
                    f"gateway capture_order failed: {type(exc).__name__}"
                ) from exc
            self.storage.set_attempt_status(
                attempt_id, REQUIRES_REVIEW, (CAPTURE_PENDING,)
            )
            raise AmbiguousCheckoutError(
                f"capture outcome unknown for attempt {attempt_id}: "
                f"{type(exc).__name__}"
            ) from exc

        if response.get("id") != attempt.paypal_order_id:
            self.storage.set_attempt_status(
                attempt_id, REQUIRES_REVIEW, (CAPTURE_PENDING,)
            )
            raise CheckoutError("PayPal capture response order id did not match")

        captures = self._captures_from_order(response)
        completed = next(
            (c for c in captures if c.get("status") == "COMPLETED"), None
        )
        if completed is None:
            denied = next((c for c in captures if c.get("status") == "DENIED"), None)
            if denied is not None:
                self.storage.set_attempt_status(
                    attempt_id, FAILED, (CAPTURE_PENDING,)
                )
                current = self.storage.get_attempt(attempt_id=attempt_id)
                return {"attempt_id": attempt_id, "status": current.status}
            pending = next((c for c in captures if c.get("status") == "PENDING"), None)
            if pending is not None:
                # No fake success: stay CAPTURE_PENDING until webhook/reconcile.
                current = self.storage.get_attempt(attempt_id=attempt_id)
                return {"attempt_id": attempt_id, "status": current.status}
            self.storage.set_attempt_status(attempt_id, REQUIRES_REVIEW, (CAPTURE_PENDING,))
            raise AmbiguousCheckoutError(
                "capture response had no COMPLETED or PENDING capture"
            )

        cap_amount = (completed.get("amount") or {})
        if (
            str(cap_amount.get("value", "")) != expected
            or str(cap_amount.get("currency_code", "")) != quote.currency
        ):
            self.storage.set_attempt_status(attempt_id, REQUIRES_REVIEW, (CAPTURE_PENDING,))
            raise AmountMismatch("capture amount differs from quote snapshot")

        capture_id = completed.get("id")
        if not capture_id:
            self.storage.set_attempt_status(attempt_id, REQUIRES_REVIEW, (CAPTURE_PENDING,))
            raise CheckoutError("capture response did not include a capture identity")
        try:
            return self.storage.finalize_capture(attempt_id, capture_id, to_decimal(expected), quote.currency, now)
        except DuplicateCapture as exc:
            self.storage.set_attempt_status(attempt_id, REQUIRES_REVIEW, (CAPTURE_PENDING,))
            raise CheckoutError("capture identity conflicts with persisted payment") from exc

    def cancel_before_capture(
        self, buyer_id: str, attempt_id: int, paypal_order_id: str
    ) -> bool:
        """Cancel only the owning buyer's matching, uncaptured PayPal order."""
        attempt = self.storage.get_attempt(attempt_id=attempt_id)
        eligible = (ORDER_CREATED, AWAITING_BUYER_APPROVAL, APPROVED)
        if (
            attempt is None
            or attempt.buyer_id != buyer_id
            or attempt.paypal_order_id != paypal_order_id
            or attempt.status not in eligible
        ):
            return False

        try:
            order = self.gateway.get_order(paypal_order_id)
        except Exception:
            # Leaving the buyer's checkout is not proof of remote cancellation.
            return self.storage.set_attempt_status(attempt_id, REQUIRES_REVIEW, eligible)
        if order.get("id") != paypal_order_id:
            return self.storage.set_attempt_status(attempt_id, REQUIRES_REVIEW, eligible)
        if order.get("status") == "VOIDED" and not self._captures_from_order(order):
            return self.storage.set_attempt_status(attempt_id, CANCELED, eligible)
        return self.storage.set_attempt_status(attempt_id, REQUIRES_REVIEW, eligible)

    # -- reconcile ----------------------------------------------------------

    def recover_created_order(self, attempt_id: int, paypal_order_id: str) -> dict:
        """Merchant recovery after create timed out, with strict remote correlation.

        The HTTP caller must authenticate as merchant. The supplied ID alone
        grants no trust: PayPal must echo our original quote and attempt IDs.
        """
        attempt = self.storage.get_attempt(attempt_id=attempt_id)
        if attempt is None or attempt.status != REQUIRES_REVIEW or attempt.paypal_order_id:
            raise CheckoutError('only an unlinked creation awaiting review can be recovered')
        order = self.gateway.get_order(paypal_order_id)
        quote = self.storage.quote_to_data(self.storage.get_quote_by_pk(attempt.cart_quote_id))
        units = order.get('purchase_units') or []
        if (order.get('id') != paypal_order_id or len(units) != 1
                or units[0].get('custom_id') != str(attempt_id)
                or units[0].get('reference_id') != quote.quote_id
                or self._order_amount(order) != (format_money(quote.total), quote.currency)):
            raise CheckoutError('PayPal order does not match this checkout')
        self.storage.attach_review_order(attempt_id, paypal_order_id)
        return self.reconcile(attempt_id)

    def reconcile(self, attempt_id: int) -> dict:
        """Self-heal: read the remote order and align local state."""
        attempt = self.storage.get_attempt(attempt_id=attempt_id)
        if attempt is None:
            raise CheckoutError(f"unknown attempt {attempt_id}")
        if attempt.status == PAID:
            return {"attempt_id": attempt_id, "status": PAID}
        if not attempt.paypal_order_id:
            self.storage.set_attempt_status(
                attempt_id,
                REQUIRES_REVIEW,
                (
                    ORDER_CREATED,
                    AWAITING_BUYER_APPROVAL,
                    APPROVED,
                    CAPTURE_PENDING,
                    REQUIRES_REVIEW,
                ),
            )
            current = self.storage.get_attempt(attempt_id=attempt_id)
            return {"attempt_id": attempt_id, "status": current.status, "requires_review": True}
        order = self.gateway.get_order(attempt.paypal_order_id)
        remote_status = order.get("status")

        if order.get("id") != attempt.paypal_order_id:
            self.storage.set_attempt_status(
                attempt_id,
                REQUIRES_REVIEW,
                (
                    ORDER_CREATED,
                    AWAITING_BUYER_APPROVAL,
                    APPROVED,
                    CAPTURE_PENDING,
                    REQUIRES_REVIEW,
                ),
            )
            current = self.storage.get_attempt(attempt_id=attempt_id)
            return {"attempt_id": attempt_id, "status": current.status, "requires_review": True}

        quote = self.storage.quote_to_data(
            self.storage.get_quote_by_pk(attempt.cart_quote_id)
        )
        value, currency = self._order_amount(order)
        if value != format_money(quote.total) or currency != quote.currency:
            self.storage.set_attempt_status(
                attempt_id,
                REQUIRES_REVIEW,
                (ORDER_CREATED, AWAITING_BUYER_APPROVAL, APPROVED, REQUIRES_REVIEW),
            )
            current = self.storage.get_attempt(attempt_id=attempt_id)
            return {"attempt_id": attempt_id, "status": current.status, "requires_review": True}

        captures = self._captures_from_order(order)
        completed = next((c for c in captures if c.get("status") == "COMPLETED"), None)
        if completed is not None:
            cap_amount = (completed.get("amount") or {})
            value = str(cap_amount.get("value", ""))
            currency = str(cap_amount.get("currency_code", ""))
            if value == format_money(quote.total) and currency == quote.currency:
                capture_id = completed.get("id")
                if capture_id:
                    try:
                        return self.storage.finalize_capture(attempt_id, capture_id, to_decimal(value), currency, self.clock())
                    except DuplicateCapture:
                        pass
                self.storage.set_attempt_status(attempt_id, REQUIRES_REVIEW,
                    (ORDER_CREATED, AWAITING_BUYER_APPROVAL, APPROVED, CAPTURE_PENDING, REQUIRES_REVIEW))
                current = self.storage.get_attempt(attempt_id=attempt_id)
                return {"attempt_id": attempt_id, "status": current.status, "requires_review": True}
            self.storage.set_attempt_status(
                attempt_id,
                REQUIRES_REVIEW,
                (
                    ORDER_CREATED,
                    AWAITING_BUYER_APPROVAL,
                    APPROVED,
                    CAPTURE_PENDING,
                    REQUIRES_REVIEW,
                ),
            )
            current = self.storage.get_attempt(attempt_id=attempt_id)
            return {"attempt_id": attempt_id, "status": current.status, "requires_review": True}

        if any(capture.get("status") == "DENIED" for capture in captures):
            self.storage.set_attempt_status(
                attempt_id,
                FAILED,
                (ORDER_CREATED, AWAITING_BUYER_APPROVAL, APPROVED,
                 CAPTURE_PENDING, REQUIRES_REVIEW),
            )
            current = self.storage.get_attempt(attempt_id=attempt_id)
            return {"attempt_id": attempt_id, "status": current.status}

        if any(capture.get("status") == "PENDING" for capture in captures):
            self.storage.set_attempt_status(
                attempt_id,
                CAPTURE_PENDING,
                (ORDER_CREATED, AWAITING_BUYER_APPROVAL, APPROVED, REQUIRES_REVIEW),
            )
            current = self.storage.get_attempt(attempt_id=attempt_id)
            return {"attempt_id": attempt_id, "status": current.status}

        if remote_status == "COMPLETED":
            self.storage.set_attempt_status(
                attempt_id,
                REQUIRES_REVIEW,
                (
                    ORDER_CREATED,
                    AWAITING_BUYER_APPROVAL,
                    APPROVED,
                    CAPTURE_PENDING,
                    REQUIRES_REVIEW,
                ),
            )
            current = self.storage.get_attempt(attempt_id=attempt_id)
            return {"attempt_id": attempt_id, "status": current.status, "requires_review": True}

        if remote_status == "APPROVED":
            current_state = attempt.status
            if current_state in (CAPTURE_PENDING, REQUIRES_REVIEW):
                updated_at = attempt.updated_at
                if updated_at.tzinfo is None:
                    updated_at = updated_at.replace(tzinfo=UTC)
                ownership_is_fresh = (
                    attempt.capture_request_id is not None
                    and self.clock() - updated_at < CAPTURE_OWNERSHIP_TTL
                )
                if ownership_is_fresh:
                    return {"attempt_id": attempt_id, "status": current_state}
                changed = self.storage.set_attempt_status(
                    attempt_id, AWAITING_BUYER_APPROVAL, (current_state,)
                )
                if not changed:
                    attempt = self.storage.get_attempt(attempt_id=attempt_id)
                    return {"attempt_id": attempt_id, "status": attempt.status}
            elif current_state == ORDER_CREATED:
                self.storage.set_attempt_status(
                    attempt_id, AWAITING_BUYER_APPROVAL, (ORDER_CREATED,)
                )
            elif current_state not in (AWAITING_BUYER_APPROVAL, APPROVED):
                return {"attempt_id": attempt_id, "status": current_state}
            return {
                "attempt_id": attempt_id,
                "status": AWAITING_BUYER_APPROVAL,
            }
        return {"attempt_id": attempt_id, "status": attempt.status}

    # -- status view --------------------------------------------------------

    def get_order_status(self, actor_id: str, attempt_id: int) -> dict:
        attempt = self.storage.get_attempt(attempt_id=attempt_id)
        if attempt is None:
            raise CheckoutError(f"unknown attempt {attempt_id}")
        # Buyer or merchant (actor marked 'merchant:*') may view; redacted.
        if attempt.buyer_id != actor_id and not str(actor_id).startswith("merchant:"):
            raise ForbiddenBuyer(actor_id)
        return {
            "attempt_id": attempt.id,
            "status": attempt.status,
            "paypal_order_id": attempt.paypal_order_id,
        }
