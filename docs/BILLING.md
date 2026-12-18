# Billing & Backend Payment Architecture

LostRevenue implements a provider-agnostic backend billing service (`backend/app/billing/`):

- **Subscription Plans**: Free ($0), Pro ($19/mo), Agency ($79/mo), Business ($149/mo) — stored in PostgreSQL `subscription_plans` and fully configurable.
- **Backend-Only Payment Gateway**: Pesapal v3 API (`backend/app/billing/pesapal.py`) handles OAuth token acquisition (`/api/Auth/RequestToken`), IPN registration (`/api/URLSetup/RegisterIPN`), order submission (`/api/Transactions/SubmitOrderRequest`), and transaction status reconciliation (`/api/Transactions/GetTransactionStatus`).
- **UI Isolation**: Payment gateway branding and credentials remain strictly on the backend. Frontend billing endpoints (`/api/v1/billing/*`) never expose provider names or secrets.
- **Webhook / IPN Reconciliation**: `GET|POST /api/v1/billing/webhooks/provider` verifies `OrderTrackingId` against the gateway before activating subscriptions.
- **Local Development Mode**: When `PAYMENT_PROVIDER=local` (or credentials are unset), `LocalDevPaymentProvider` activates plans locally and marks transactions `is_development=true` so development billing is never misrepresented as a real financial charge.
