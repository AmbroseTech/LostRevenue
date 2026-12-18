from __future__ import annotations

import math
from typing import Any, Optional


def calculate_revenue_scenarios(
    *,
    business_model: str,
    monthly_visitors: int,
    current_conversion_rate: float,  # percentage e.g. 2.0 for 2.0%
    average_order_value: float,
    gross_margin_pct: Optional[float] = None,
    lead_to_customer_rate: Optional[float] = None,  # percentage for lead_generation
    target_rates: Optional[list[float]] = None,
) -> dict[str, Any]:
    """Transparent financial impact calculator. All projections are clearly labelled hypothetical."""
    if monthly_visitors <= 0:
        raise ValueError("monthly_visitors must be greater than 0.")
    if current_conversion_rate <= 0 or current_conversion_rate > 100:
        raise ValueError("current_conversion_rate must be between 0 and 100.")
    if average_order_value <= 0:
        raise ValueError("average_order_value must be greater than 0.")

    rate_dec = current_conversion_rate / 100.0
    ltc_dec = (lead_to_customer_rate / 100.0) if (business_model == "lead_generation" and lead_to_customer_rate) else 1.0
    margin_dec = (gross_margin_pct / 100.0) if gross_margin_pct is not None else None

    baseline_conversions = monthly_visitors * rate_dec * ltc_dec
    baseline_revenue = baseline_conversions * average_order_value
    baseline_gross_profit = (baseline_revenue * margin_dec) if margin_dec is not None else None

    if not target_rates:
        target_rates = [
            round(min(100.0, current_conversion_rate * 1.10), 2),
            round(min(100.0, current_conversion_rate * 1.25), 2),
            round(min(100.0, current_conversion_rate * 1.50), 2),
        ]

    scenarios = []
    labels = ["Conservative (+10% relative)", "Moderate (+25% relative)", "Ambitious (+50% relative)"]
    for idx, t_rate in enumerate(target_rates):
        t_dec = t_rate / 100.0
        proj_conv = monthly_visitors * t_dec * ltc_dec
        proj_rev = proj_conv * average_order_value
        monthly_diff = proj_rev - baseline_revenue
        annual_diff = monthly_diff * 12.0
        item: dict[str, Any] = {
            "label": labels[idx] if idx < len(labels) else f"Scenario {idx + 1}",
            "hypothetical_conversion_rate_pct": round(t_rate, 2),
            "projected_monthly_conversions": round(proj_conv, 1),
            "projected_monthly_revenue_usd": round(proj_rev, 2),
            "monthly_revenue_difference_usd": round(monthly_diff, 2),
            "annual_revenue_difference_usd": round(annual_diff, 2),
            "is_hypothetical": True,
        }
        if margin_dec is not None and baseline_gross_profit is not None:
            item["monthly_gross_profit_difference_usd"] = round((proj_rev * margin_dec) - baseline_gross_profit, 2)
        scenarios.append(item)

    return {
        "business_model": business_model,
        "disclaimer": (
            "All projected figures are hypothetical scenarios calculated strictly from user-supplied inputs. "
            "They are not guaranteed outcomes and should not be summed across overlapping issues."
        ),
        "baseline": {
            "monthly_visitors": monthly_visitors,
            "current_conversion_rate_pct": round(current_conversion_rate, 2),
            "average_order_value_usd": round(average_order_value, 2),
            "estimated_monthly_conversions": round(baseline_conversions, 1),
            "estimated_monthly_revenue_usd": round(baseline_revenue, 2),
            "estimated_annual_revenue_usd": round(baseline_revenue * 12.0, 2),
            "estimated_monthly_gross_profit_usd": round(baseline_gross_profit, 2) if baseline_gross_profit is not None else None,
        },
        "scenarios": scenarios,
    }


def calculate_experiment_significance(
    control_visitors: int,
    control_conversions: int,
    variant_visitors: int,
    variant_conversions: int,
) -> dict[str, Any]:
    """Two-proportion z-test with conservative sample-size guardrails."""
    if control_visitors <= 0 or variant_visitors <= 0:
        return {
            "status": "insufficient_data",
            "message": "Both control and variant require observed visitor counts before evaluating results.",
            "is_significant": False,
        }

    p1 = control_conversions / control_visitors
    p2 = variant_conversions / variant_visitors
    abs_lift = p2 - p1
    rel_lift = ((p2 - p1) / p1 * 100.0) if p1 > 0 else None

    pooled = (control_conversions + variant_conversions) / (control_visitors + variant_visitors)
    se = math.sqrt(max(1e-12, pooled * (1.0 - pooled) * (1.0 / control_visitors + 1.0 / variant_visitors)))
    z_score = abs_lift / se
    # Two-tailed p-value via normal survival function erfc
    p_value = math.erfc(abs(z_score) / math.sqrt(2.0))

    se_diff = math.sqrt(
        max(
            1e-12,
            (p1 * (1.0 - p1) / control_visitors) + (p2 * (1.0 - p2) / variant_visitors),
        )
    )
    ci_low = abs_lift - 1.96 * se_diff
    ci_high = abs_lift + 1.96 * se_diff

    min_sample_ok = control_visitors >= 100 and variant_visitors >= 100
    is_significant = bool(min_sample_ok and p_value < 0.05)

    if not min_sample_ok:
        verdict = "Sample size too small (recommend at least 100 visitors per arm) — do not declare a winner yet."
    elif is_significant and abs_lift > 0:
        verdict = "Statistically significant positive lift observed (p < 0.05)."
    elif is_significant and abs_lift < 0:
        verdict = "Statistically significant negative change observed (p < 0.05)."
    else:
        verdict = "No statistically significant difference detected at 95% confidence."

    return {
        "status": "evaluated",
        "control_rate_pct": round(p1 * 100.0, 2),
        "variant_rate_pct": round(p2 * 100.0, 2),
        "absolute_lift_pct_points": round(abs_lift * 100.0, 2),
        "relative_lift_pct": round(rel_lift, 2) if rel_lift is not None else None,
        "z_score": round(z_score, 3),
        "p_value": round(p_value, 4),
        "confidence_interval_95_pct_points": [round(ci_low * 100.0, 2), round(ci_high * 100.0, 2)],
        "is_significant": is_significant,
        "verdict": verdict,
    }
