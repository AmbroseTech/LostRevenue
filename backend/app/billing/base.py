from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Any, Optional


@dataclass
class CheckoutSessionResult:
    merchant_reference: str
    order_tracking_id: str
    checkout_url: Optional[str]
    status: str  # pending | completed
    is_development: bool = False
    raw_metadata: dict[str, Any] = field(default_factory=dict)


@dataclass
class TransactionStatusResult:
    order_tracking_id: str
    merchant_reference: Optional[str]
    status: str  # completed | pending | failed | cancelled
    payment_method: Optional[str] = None
    amount: Optional[float] = None
    currency: Optional[str] = None
    raw_metadata: dict[str, Any] = field(default_factory=dict)


class PaymentProvider(ABC):
    """Backend-only payment provider abstraction. Provider identity is never surfaced in UI responses."""

    @abstractmethod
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
        raise NotImplementedError

    @abstractmethod
    def verify_transaction(self, order_tracking_id: str) -> TransactionStatusResult:
        raise NotImplementedError
