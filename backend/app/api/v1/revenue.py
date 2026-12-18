from __future__ import annotations

from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, get_default_workspace, get_user_workspace_ids
from app.core.database import get_db
from app.models.models import RevenueScenario, User
from app.revenue.calculator import calculate_revenue_scenarios

router = APIRouter(prefix="/revenue", tags=["Revenue Calculator"])


class CalculateRequest(BaseModel):
    business_model: str = Field(default="ecommerce")
    monthly_visitors: int = Field(gt=0, le=100_000_000)
    current_conversion_rate: float = Field(gt=0.0, le=100.0)
    average_order_value: float = Field(gt=0.0, le=1_000_000.0)
    gross_margin_pct: Optional[float] = Field(default=None, ge=0.0, le=100.0)
    lead_to_customer_rate: Optional[float] = Field(default=None, gt=0.0, le=100.0)
    target_rates: Optional[list[float]] = None


class SaveScenarioRequest(CalculateRequest):
    name: str = Field(min_length=2, max_length=150)
    website_id: Optional[str] = None
    assumptions_note: Optional[str] = Field(default=None, max_length=1000)


@router.post("/calculate")
def calculate_stateless(payload: CalculateRequest):
    """Public interactive scenario calculator (does not invent inputs)."""
    try:
        return calculate_revenue_scenarios(
            business_model=payload.business_model,
            monthly_visitors=payload.monthly_visitors,
            current_conversion_rate=payload.current_conversion_rate,
            average_order_value=payload.average_order_value,
            gross_margin_pct=payload.gross_margin_pct,
            lead_to_customer_rate=payload.lead_to_customer_rate,
            target_rates=payload.target_rates,
        )
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc))


@router.post("/scenarios", status_code=status.HTTP_201_CREATED)
def create_scenario(
    payload: SaveScenarioRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    calc = calculate_revenue_scenarios(
        business_model=payload.business_model,
        monthly_visitors=payload.monthly_visitors,
        current_conversion_rate=payload.current_conversion_rate,
        average_order_value=payload.average_order_value,
        gross_margin_pct=payload.gross_margin_pct,
        lead_to_customer_rate=payload.lead_to_customer_rate,
        target_rates=payload.target_rates,
    )
    ws = get_default_workspace(db, user)
    row = RevenueScenario(
        workspace_id=ws.id,
        website_id=payload.website_id,
        created_by=user.id,
        name=payload.name.strip(),
        business_model=payload.business_model,
        monthly_visitors=payload.monthly_visitors,
        current_conversion_rate=payload.current_conversion_rate,
        average_order_value=payload.average_order_value,
        gross_margin_pct=payload.gross_margin_pct,
        lead_to_customer_rate=payload.lead_to_customer_rate,
        assumptions_note=payload.assumptions_note,
        baseline_result=calc["baseline"],
        scenarios=calc["scenarios"],
    )
    db.add(row)
    db.commit()
    db.refresh(row)
    return {
        "id": row.id,
        "name": row.name,
        "business_model": row.business_model,
        "baseline": row.baseline_result,
        "scenarios": row.scenarios,
        "assumptions_note": row.assumptions_note,
        "disclaimer": calc["disclaimer"],
        "created_at": row.created_at.isoformat(),
    }


@router.get("/scenarios")
def list_scenarios(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    ws_ids = get_user_workspace_ids(db, user.id)
    rows = (
        db.query(RevenueScenario)
        .filter(RevenueScenario.workspace_id.in_(ws_ids))
        .order_by(RevenueScenario.created_at.desc())
        .all()
    )
    return {
        "items": [
            {
                "id": r.id,
                "name": r.name,
                "business_model": r.business_model,
                "monthly_visitors": r.monthly_visitors,
                "current_conversion_rate": r.current_conversion_rate,
                "average_order_value": r.average_order_value,
                "baseline": r.baseline_result,
                "scenarios": r.scenarios,
                "assumptions_note": r.assumptions_note,
                "created_at": r.created_at.isoformat(),
            }
            for r in rows
        ]
    }
