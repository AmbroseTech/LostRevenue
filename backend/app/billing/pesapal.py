from __future__ import annotations

import httpx

from app.billing.base import CheckoutSessionResult, PaymentProvider, TransactionStatusResult
from app.core.config import Settings


class PesapalPaymentProvider(PaymentProvider):
    """Backend-only Pesapal v3 API integration (OAuth token, IPN registration, SubmitOrderRequest, GetTransactionStatus)."""

    def __init__(self, settings: Settings):
        self.settings = settings
        self.base_url = settings.pesapal_base_url.rstrip("/")

    def _request_token(self, client: httpx.Client) -> str:
        if not self.settings.PESAPAL_CONSUMER_KEY or not self.settings.PESAPAL_CONSUMER_SECRET:
            raise RuntimeError("Payment gateway credentials are not configured.")

        resp = client.post(
            f"{self.base_url}/api/Auth/RequestToken",
            json={
                "consumer_key": self.settings.PESAPAL_CONSUMER_KEY,
                "consumer_secret": self.settings.PESAPAL_CONSUMER_SECRET,
            },
            headers={"Accept": "application/json", "Content-Type": "application/json"},
        )
        resp.raise_for_status()
        data = resp.json()
        token = data.get("token")
        if not token:
            raise RuntimeError("Payment gateway authentication failed to return a token.")
        return token

    def _ensure_ipn_id(self, client: httpx.Client, token: str) -> str:
        if self.settings.PESAPAL_IPN_ID:
            return self.settings.PESAPAL_IPN_ID

        resp = client.post(
            f"{self.base_url}/api/URLSetup/RegisterIPN",
            json={
                "url": self.settings.PESAPAL_IPN_URL,
                "ipn_notification_type": "GET",
            },
            headers={
                "Authorization": f"Bearer {token}",
                "Accept": "application/json",
                "Content-Type": "application/json",
            },
        )
        resp.raise_for_status()
        data = resp.json()
        ipn_id = data.get("ipn_id")
        if not ipn_id:
            raise RuntimeError("Payment gateway IPN registration failed.")
        return ipn_id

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
        parts = (customer_name or "Customer").strip().split(" ", 1)
        first_name = parts[0]
        last_name = parts[1] if len(parts) > 1 else ""

        with httpx.Client(timeout=httpx.Timeout(20.0)) as client:
            token = self._request_token(client)
            ipn_id = self._ensure_ipn_id(client, token)

            payload = {
                "id": merchant_reference,
                "currency": currency or self.settings.PESAPAL_CURRENCY,
                "amount": round(float(amount), 2),
                "description": description[:100],
                "callback_url": callback_url or self.settings.PESAPAL_CALLBACK_URL,
                "notification_id": ipn_id,
                "billing_address": {
                    "email_address": customer_email,
                    "first_name": first_name,
                    "last_name": last_name,
                },
            }
            resp = client.post(
                f"{self.base_url}/api/Transactions/SubmitOrderRequest",
                json=payload,
                headers={
                    "Authorization": f"Bearer {token}",
                    "Accept": "application/json",
                    "Content-Type": "application/json",
                },
            )
            resp.raise_for_status()
            data = resp.json()

        tracking_id = data.get("order_tracking_id")
        redirect_url = data.get("redirect_url")
        if not tracking_id or not redirect_url:
            raise RuntimeError("Payment gateway did not return a checkout session.")

        return CheckoutSessionResult(
            merchant_reference=merchant_reference,
            order_tracking_id=tracking_id,
            checkout_url=redirect_url,
            status="pending",
            is_development=False,
            raw_metadata={"status": data.get("status"), "error": data.get("error")},
        )

    def verify_transaction(self, order_tracking_id: str) -> TransactionStatusResult:
        with httpx.Client(timeout=httpx.Timeout(20.0)) as client:
            token = self._request_token(client)
            resp = client.get(
                f"{self.base_url}/api/Transactions/GetTransactionStatus",
                params={"orderTrackingId": order_tracking_id},
                headers={
                    "Authorization": f"Bearer {token}",
                    "Accept": "application/json",
                },
            )
            resp.raise_for_status()
            data = resp.json()

        code = int(data.get("status_code", 0))
        if code == 1:
            mapped = "completed"
        elif code == 2:
            mapped = "failed"
        elif code == 3:
            mapped = "cancelled"
        else:
            mapped = "pending"

        return TransactionStatusResult(
            order_tracking_id=order_tracking_id,
            merchant_reference=data.get("merchant_reference"),
            status=mapped,
            payment_method=data.get("payment_method"),
            amount=float(data["amount"]) if data.get("amount") is not None else None,
            currency=data.get("currency"),
            raw_metadata={"status_code": code, "payment_status_description": data.get("payment_status_description")},
        )
