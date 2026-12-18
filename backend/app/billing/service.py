from __future__ import annotations

from datetime import datetime, timedelta, timezone
from sqlalchemy.orm import Session

from app.billing.base import PaymentProvider
from app.billing.local import LocalDevPaymentProvider
from app.billing.pesapal import PesapalPaymentProvider
from app.core.config import get_settings
from app.models.models import BillingTransaction, Subscription, SubscriptionPlan, UsageEvent, User

DEFAULT_PLANS = [
    {
        "code": "free",
        "name": "Free",
        "price_monthly_usd": 0.0,
        "max_websites": 2,
        "max_audits_per_month": 5,
        "max_pages_per_audit": 3,
        "max_team_members": 1,
        "white_label_reports": False,
        "monitoring_enabled": False,
        "experiments_enabled": False,
        "api_access": False,
        "features": [
            "Up to 2 websites & 5 audits/month",
            "Conversion Health Score (0–100)",
            "Evidence-backed UX & technical findings",
            "Interactive Revenue Scenario Calculator",
            "Basic PDF & Markdown exports",
        ],
    },
    {
        "code": "pro",
        "name": "Pro",
        "price_monthly_usd": 19.0,
        "max_websites": 10,
        "max_audits_per_month": 40,
        "max_pages_per_audit": 10,
        "max_team_members": 3,
        "white_label_reports": False,
        "monitoring_enabled": True,
        "experiments_enabled": True,
        "api_access": False,
        "features": [
            "Up to 10 websites & 40 audits/month",
            "Multi-page crawling & full recommendations",
            "Historical score tracking & monitoring",
            "Landing Page Experiment Lab",
            "Competitor side-by-side comparisons",
        ],
    },
    {
        "code": "agency",
        "name": "Agency",
        "price_monthly_usd": 79.0,
        "max_websites": 50,
        "max_audits_per_month": 200,
        "max_pages_per_audit": 25,
        "max_team_members": 15,
        "white_label_reports": True,
        "monitoring_enabled": True,
        "experiments_enabled": True,
        "api_access": False,
        "features": [
            "Up to 50 client websites & 200 audits/month",
            "Client workspaces & team collaboration",
            "White-label branded prospect reports",
            "Agency notes on individual findings",
            "Public shareable report links & badges",
        ],
    },
    {
        "code": "business",
        "name": "Business",
        "price_monthly_usd": 149.0,
        "max_websites": 150,
        "max_audits_per_month": 600,
        "max_pages_per_audit": 50,
        "max_team_members": 50,
        "white_label_reports": True,
        "monitoring_enabled": True,
        "experiments_enabled": True,
        "api_access": True,
        "features": [
            "Up to 150 websites & 600 audits/month",
            "50 team members & enterprise workspaces",
            "Advanced analytics CSV/JSON ingestion",
            "Scheduled daily monitoring & alerts",
            "Full REST API access & custom reports",
        ],
    },
]


def get_payment_provider() -> PaymentProvider:
    settings = get_settings()
    if settings.PAYMENT_PROVIDER.lower() == "pesapal" and settings.PESAPAL_CONSUMER_KEY and settings.PESAPAL_CONSUMER_SECRET:
        return PesapalPaymentProvider(settings)
    return LocalDevPaymentProvider()


def seed_subscription_plans(db: Session) -> None:
    for item in DEFAULT_PLANS:
        existing = db.query(SubscriptionPlan).filter(SubscriptionPlan.code == item["code"]).first()
        if not existing:
            db.add(SubscriptionPlan(**item))
    db.commit()


def get_or_create_subscription(db: Session, user: User) -> Subscription:
    sub = db.query(Subscription).filter(Subscription.user_id == user.id).first()
    if not sub:
        sub = Subscription(
            user_id=user.id,
            plan_code="free",
            status="active",
            billing_mode="live",
        )
        db.add(sub)
        db.commit()
        db.refresh(sub)
    return sub


def activate_plan_for_transaction(db: Session, tx: BillingTransaction) -> Subscription:
    user = db.query(User).filter(User.id == tx.user_id).first()
    sub = db.query(Subscription).filter(Subscription.user_id == tx.user_id).first()
    now = datetime.now(timezone.utc)
    if not sub:
        sub = Subscription(
            user_id=tx.user_id,
            plan_code=tx.plan_code,
            status="active",
            billing_mode="development" if tx.is_development else "live",
            current_period_start=now,
            current_period_end=now + timedelta(days=30),
            provider_reference=tx.order_tracking_id,
        )
        db.add(sub)
    else:
        sub.plan_code = tx.plan_code
        sub.status = "active"
        sub.billing_mode = "development" if tx.is_development else "live"
        sub.current_period_start = now
        sub.current_period_end = now + timedelta(days=30)
        sub.cancel_at_period_end = False
        sub.provider_reference = tx.order_tracking_id

    if user and user.role != "admin":
        user.role = tx.plan_code

    db.commit()
    db.refresh(sub)
    return sub


def record_usage(db: Session, user_id: str, event_type: str, quantity: int = 1) -> None:
    db.add(UsageEvent(user_id=user_id, event_type=event_type, quantity=quantity))
    db.commit()
