from __future__ import annotations

import uuid
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.billing.service import (
    activate_plan_for_transaction,
    get_or_create_subscription,
    get_payment_provider,
)
from app.core.config import get_settings
from app.core.database import get_db
from app.models.models import AuditLog, BillingTransaction, SubscriptionPlan, UsageEvent, User

router = APIRouter(prefix="/billing", tags=["Billing"])


class CheckoutRequest(BaseModel):
    plan_code: str


@router.get("/plans")
def list_plans(db: Session = Depends(get_db)):
    plans = db.query(SubscriptionPlan).filter(SubscriptionPlan.is_active.is_(True)).order_by(SubscriptionPlan.price_monthly_usd.asc()).all()
    return {
        "items": [
            {
                "code": p.code,
                "name": p.name,
                "price_monthly_usd": p.price_monthly_usd,
                "max_websites": p.max_websites,
                "max_audits_per_month": p.max_audits_per_month,
                "max_pages_per_audit": p.max_pages_per_audit,
                "max_team_members": p.max_team_members,
                "white_label_reports": p.white_label_reports,
                "monitoring_enabled": p.monitoring_enabled,
                "experiments_enabled": p.experiments_enabled,
                "api_access": p.api_access,
                "features": p.features,
            }
            for p in plans
        ]
    }


@router.get("/subscription")
def get_subscription(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    sub = get_or_create_subscription(db, user)
    plan = db.query(SubscriptionPlan).filter(SubscriptionPlan.code == sub.plan_code).first()
    audits_used = db.query(UsageEvent).filter(UsageEvent.user_id == user.id, UsageEvent.event_type == "audit_run").count()
    txs = (
        db.query(BillingTransaction)
        .filter(BillingTransaction.user_id == user.id)
        .order_by(BillingTransaction.created_at.desc())
        .limit(20)
        .all()
    )
    return {
        "subscription": {
            "id": sub.id,
            "plan_code": sub.plan_code,
            "plan_name": plan.name if plan else sub.plan_code.title(),
            "price_monthly_usd": plan.price_monthly_usd if plan else 0.0,
            "status": sub.status,
            "billing_mode": sub.billing_mode,
            "cancel_at_period_end": sub.cancel_at_period_end,
            "current_period_end": sub.current_period_end.isoformat() if sub.current_period_end else None,
        },
        "usage": {
            "audits_used": audits_used,
            "audits_limit": plan.max_audits_per_month if plan else 5,
            "max_websites": plan.max_websites if plan else 2,
        },
        "history": [
            {
                "id": t.id,
                "plan_code": t.plan_code,
                "reference": t.merchant_reference,
                "amount_usd": t.amount_usd,
                "currency": t.currency,
                "status": t.status,
                "is_development": t.is_development,
                "created_at": t.created_at.isoformat(),
            }
            for t in txs
        ],
    }


@router.post("/checkout")
def start_checkout(
    payload: CheckoutRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Initiate a subscription upgrade or downgrade. Payment gateway details remain backend-only."""
    plan = db.query(SubscriptionPlan).filter(SubscriptionPlan.code == payload.plan_code, SubscriptionPlan.is_active.is_(True)).first()
    if not plan:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Subscription plan not found.")

    if plan.code == "free":
        sub = get_or_create_subscription(db, user)
        sub.plan_code = "free"
        sub.status = "active"
        sub.cancel_at_period_end = False
        if user.role != "admin":
            user.role = "free"
        db.commit()
        return {"status": "completed", "plan_code": "free", "checkout_url": None, "is_development": False}

    settings = get_settings()
    provider = get_payment_provider()
    merchant_ref = f"LR-{plan.code.upper()}-{uuid.uuid4().hex[:12].upper()}"

    try:
        session = provider.create_checkout(
            merchant_reference=merchant_ref,
            amount=plan.price_monthly_usd,
            currency=settings.PESAPAL_CURRENCY,
            description=f"LostRevenue {plan.name} Monthly Subscription",
            customer_email=user.email,
            customer_name=user.full_name,
            callback_url=settings.PESAPAL_CALLBACK_URL,
        )
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=f"Unable to initialize payment checkout right now: {exc}",
        )

    tx = BillingTransaction(
        user_id=user.id,
        plan_code=plan.code,
        merchant_reference=merchant_ref,
        order_tracking_id=session.order_tracking_id,
        amount_usd=plan.price_monthly_usd,
        currency=settings.PESAPAL_CURRENCY,
        status=session.status,
        is_development=session.is_development,
        raw_metadata=session.raw_metadata,
    )
    db.add(tx)
    db.add(AuditLog(actor_id=user.id, action="billing.checkout_created", resource_type="billing_transaction", resource_id=merchant_ref))
    db.commit()
    db.refresh(tx)

    if session.status == "completed":
        activate_plan_for_transaction(db, tx)

    return {
        "status": tx.status,
        "plan_code": plan.code,
        "reference": merchant_ref,
        "tracking_id": session.order_tracking_id,
        "checkout_url": session.checkout_url,
        "is_development": session.is_development,
        "message": (
            "Plan updated in local development billing mode (not a real financial charge)."
            if session.is_development
            else "Checkout session ready."
        ),
    }


@router.post("/cancel")
def cancel_subscription(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    sub = get_or_create_subscription(db, user)
    sub.cancel_at_period_end = True
    db.add(AuditLog(actor_id=user.id, action="billing.subscription_cancel_scheduled", resource_type="subscription", resource_id=sub.id))
    db.commit()
    return {"message": "Subscription cancellation scheduled for the end of the current billing period."}


@router.get("/reconcile/{tracking_id}")
def reconcile_transaction(
    tracking_id: str,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    tx = (
        db.query(BillingTransaction)
        .filter(BillingTransaction.order_tracking_id == tracking_id, BillingTransaction.user_id == user.id)
        .first()
    )
    if not tx:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Transaction not found.")

    provider = get_payment_provider()
    result = provider.verify_transaction(tracking_id)
    tx.status = result.status
    tx.raw_metadata = result.raw_metadata
    db.commit()

    if result.status == "completed":
        activate_plan_for_transaction(db, tx)

    return {"reference": tx.merchant_reference, "status": tx.status, "plan_code": tx.plan_code}


@router.api_route("/webhooks/provider", methods=["GET", "POST"])
def payment_webhook_ipn(
    OrderTrackingId: Optional[str] = Query(default=None),
    OrderMerchantReference: Optional[str] = Query(default=None),
    OrderNotificationType: Optional[str] = Query(default=None),
    db: Session = Depends(get_db),
):
    """Backend IPN / webhook listener for asynchronous payment confirmation and subscription reconciliation."""
    if not OrderTrackingId:
        return {"status": "ignored"}

    tx = db.query(BillingTransaction).filter(BillingTransaction.order_tracking_id == OrderTrackingId).first()
    if not tx and OrderMerchantReference:
        tx = db.query(BillingTransaction).filter(BillingTransaction.merchant_reference == OrderMerchantReference).first()

    if not tx:
        return {"orderNotificationType": OrderNotificationType or "IPNCHANGE", "orderTrackingId": OrderTrackingId, "status": 500}

    provider = get_payment_provider()
    try:
        verified = provider.verify_transaction(OrderTrackingId)
        tx.status = verified.status
        tx.raw_metadata = verified.raw_metadata
        db.commit()
        if verified.status == "completed":
            activate_plan_for_transaction(db, tx)
    except Exception:
        return {"orderNotificationType": OrderNotificationType or "IPNCHANGE", "orderTrackingId": OrderTrackingId, "status": 500}

    return {
        "orderNotificationType": OrderNotificationType or "IPNCHANGE",
        "orderTrackingId": OrderTrackingId,
        "orderMerchantReference": tx.merchant_reference,
        "status": 200,
    }
