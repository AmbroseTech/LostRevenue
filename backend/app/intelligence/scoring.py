from __future__ import annotations

from typing import Any

from app.analyzers.conversion import RawFinding

SEVERITY_SCORES = {
    "critical": 100.0,
    "high": 80.0,
    "medium": 55.0,
    "low": 30.0,
    "informational": 10.0,
}

CONFIDENCE_SCORES = {
    "high": 100.0,
    "medium": 70.0,
    "low": 35.0,
}

DIFFICULTY_EASE_SCORES = {
    "easy": 95.0,
    "medium": 65.0,
    "hard": 30.0,
}

CONVERSION_RELEVANCE = {
    "conversion_friction": 100.0,
    "messaging": 90.0,
    "forms": 90.0,
    "pricing": 88.0,
    "trust": 85.0,
    "mobile": 82.0,
    "performance": 78.0,
    "navigation": 72.0,
    "technical": 75.0,
    "accessibility": 68.0,
}

DEFAULT_PRIORITY_WEIGHTS = {
    "severity": 0.30,
    "affected_pages": 0.15,
    "confidence": 0.20,
    "conversion_relevance": 0.20,
    "ease_of_remediation": 0.15,
}

SCORE_CATEGORY_WEIGHTS = {
    "value_proposition": 0.15,
    "cta_effectiveness": 0.15,
    "trust_and_credibility": 0.15,
    "user_experience": 0.15,
    "mobile_experience": 0.15,
    "technical_performance": 0.15,
    "forms_and_navigation": 0.10,
}

FINDING_TO_SCORE_CATEGORY = {
    "messaging": "value_proposition",
    "conversion_friction": "cta_effectiveness",
    "trust": "trust_and_credibility",
    "pricing": "user_experience",
    "accessibility": "user_experience",
    "mobile": "mobile_experience",
    "technical": "technical_performance",
    "performance": "technical_performance",
    "forms": "forms_and_navigation",
    "navigation": "forms_and_navigation",
}

SEVERITY_PENALTIES = {
    "critical": 28.0,
    "high": 18.0,
    "medium": 10.0,
    "low": 5.0,
    "informational": 0.0,
}


def compute_priority(
    finding: RawFinding,
    *,
    affected_page_count: int = 1,
    total_pages: int = 1,
    weights: dict[str, float] | None = None,
) -> tuple[float, str]:
    """Transparent 5-factor prioritization algorithm."""
    w = weights or DEFAULT_PRIORITY_WEIGHTS
    sev = SEVERITY_SCORES.get(finding.severity, 50.0)
    conf = CONFIDENCE_SCORES.get(finding.confidence, 60.0)
    rel = CONVERSION_RELEVANCE.get(finding.category, 70.0)
    ease = DIFFICULTY_EASE_SCORES.get(finding.implementation_difficulty, 60.0)
    page_ratio = min(100.0, (affected_page_count / max(1, total_pages)) * 100.0)

    score = (
        sev * w["severity"]
        + page_ratio * w["affected_pages"]
        + conf * w["confidence"]
        + rel * w["conversion_relevance"]
        + ease * w["ease_of_remediation"]
    )
    score = round(min(100.0, max(0.0, score)), 1)

    # Guardrail: never classify a low-confidence observation as a confirmed critical priority
    if finding.confidence == "low" and score >= 80.0:
        score = 74.0

    if score >= 80.0:
        label = "critical"
    elif score >= 65.0:
        label = "high"
    elif score >= 45.0:
        label = "medium"
    else:
        label = "low"

    return score, label


def calculate_conversion_health_score(
    findings: list[RawFinding],
    *,
    pages_scanned: int = 1,
    browser_rendered: bool = True,
) -> dict[str, Any]:
    """Calculate the LostRevenue Conversion Health Score (0-100) from observed findings."""
    if pages_scanned <= 0:
        return {
            "overall_score": 0.0,
            "confidence": "low",
            "category_scores": {k: 0.0 for k in SCORE_CATEGORY_WEIGHTS},
            "disclaimer": "No pages were successfully scanned.",
        }

    penalties = {k: 0.0 for k in SCORE_CATEGORY_WEIGHTS}
    for f in findings:
        bucket = FINDING_TO_SCORE_CATEGORY.get(f.category, "user_experience")
        conf_multiplier = 1.0 if f.confidence == "high" else 0.8 if f.confidence == "medium" else 0.5
        penalties[bucket] += SEVERITY_PENALTIES.get(f.severity, 5.0) * conf_multiplier

    # Normalize penalty by pages scanned so multi-page scans aren't unfairly zeroed out
    norm = max(1.0, pages_scanned ** 0.5)
    category_scores: dict[str, float] = {}
    for cat in SCORE_CATEGORY_WEIGHTS:
        # Cap baseline at 92 when browser rendering wasn't available to avoid inflating incomplete scans
        ceiling = 100.0 if browser_rendered else 92.0
        raw_val = ceiling - (penalties[cat] / norm)
        category_scores[cat] = round(max(10.0, min(ceiling, raw_val)), 1)

    overall = sum(category_scores[c] * w for c, w in SCORE_CATEGORY_WEIGHTS.items())
    overall = round(max(0.0, min(100.0, overall)), 1)

    confidence = "high" if (browser_rendered and pages_scanned >= 2) else "medium" if pages_scanned >= 1 else "low"

    return {
        "overall_score": overall,
        "confidence": confidence,
        "category_scores": category_scores,
        "disclaimer": (
            "Heuristic website conversion health score based on directly inspected signals. "
            "It is not a measured conversion rate or guaranteed revenue forecast."
        ),
    }
