from __future__ import annotations

import uuid

from app.billing.base import CheckoutSessionResult, PaymentProvider, TransactionStatusResult


class LocalDevPaymentProvider(PaymentProvider):
    """Local development billing mode. Clearly marked as non-production / development."""

    def create_checkout(
        self,
        *,
        merchant_reference: str,
        amount: float,
        currency: str,
        description: str,
        customer_email: str,
        customer_name: str,
        callback_url: str,
    ) -> CheckoutSessionResult:
        tracking_id = f"dev-trk-{uuid.uuid4().hex[:16]}"
        return CheckoutSessionResult(
            merchant_reference=merchant_reference,
            order_tracking_id=tracking_id,
            checkout_url=None,
            status="completed",
            is_development=True,
            raw_metadata={
                "mode": "local_development",
                "note": "Development billing mode — not a real financial transaction.",
                "amount": amount,
                "currency": currency,
            },
        )

    def verify_transaction(self, order_tracking_id: str) -> TransactionStatusResult:
        return TransactionStatusResult(
            order_tracking_id=order_tracking_id,
            merchant_reference=None,
            status="completed",
            payment_method="development_mode",
            raw_metadata={"mode": "local_development"},
        )
