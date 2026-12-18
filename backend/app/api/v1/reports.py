from __future__ import annotations

import re
import secrets
from datetime import datetime, timedelta, timezone
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, get_user_workspace_ids
from app.core.database import get_db
from app.core.security import hash_password, verify_password
from app.models.models import ConversionFinding, Report, ScanJob, User, Website
from app.reports.generator import generate_markdown_report, generate_pdf_report, generate_score_card_svg

router = APIRouter(tags=["Reports"])


class CreateReportRequest(BaseModel):
    scan_job_id: str
    title: Optional[str] = Field(default=None, max_length=200)
    is_public: bool = False
    white_label: bool = False
    agency_brand_name: Optional[str] = Field(default=None, max_length=150)
    expires_in_days: Optional[int] = Field(default=None, ge=1, le=365)
    password: Optional[str] = Field(default=None, min_length=4, max_length=64)


def _slugify(value: str) -> str:
    clean = re.sub(r"[^a-z0-9]+", "-", value.lower()).strip("-")
    return f"{clean[:48]}-{secrets.token_hex(3)}" if clean else f"audit-{secrets.token_hex(4)}"


def _serialize_report(r: Report, site: Website | None, job: ScanJob | None) -> dict:
    return {
        "id": r.id,
        "scan_job_id": r.scan_job_id,
        "title": r.title,
        "slug": r.slug,
        "is_public": r.is_public,
        "white_label": r.white_label,
        "agency_brand_name": r.agency_brand_name,
        "password_protected": bool(r.password_hash),
        "expires_at": r.expires_at.isoformat() if r.expires_at else None,
        "view_count": r.view_count,
        "domain": site.domain if site else "",
        "overall_score": job.overall_score if job else None,
        "created_at": r.created_at.isoformat(),
    }


@router.post("/reports", status_code=status.HTTP_201_CREATED)
def create_report(
    payload: CreateReportRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    ws_ids = get_user_workspace_ids(db, user.id)
    job = db.query(ScanJob).filter(ScanJob.id == payload.scan_job_id, ScanJob.workspace_id.in_(ws_ids)).first()
    if not job:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Audit not found.")
    site = db.query(Website).filter(Website.id == job.website_id).first()

    title = payload.title or f"Conversion Opportunity Report — {site.domain if site else job.target_url}"
    slug = _slugify(site.domain if site else "audit")
    expires_at = (
        datetime.now(timezone.utc) + timedelta(days=payload.expires_in_days)
        if payload.expires_in_days
        else None
    )

    rep = Report(
        workspace_id=job.workspace_id,
        scan_job_id=job.id,
        created_by=user.id,
        title=title,
        slug=slug,
        is_public=payload.is_public,
        white_label=payload.white_label,
        agency_brand_name=payload.agency_brand_name if payload.white_label else None,
        password_hash=hash_password(payload.password) if payload.password else None,
        expires_at=expires_at,
    )
    db.add(rep)
    db.commit()
    db.refresh(rep)
    return _serialize_report(rep, site, job)


@router.get("/reports")
def list_reports(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    ws_ids = get_user_workspace_ids(db, user.id)
    rows = db.query(Report).filter(Report.workspace_id.in_(ws_ids)).order_by(Report.created_at.desc()).all()
    items = []
    for r in rows:
        job = db.query(ScanJob).filter(ScanJob.id == r.scan_job_id).first()
        site = db.query(Website).filter(Website.id == job.website_id).first() if job else None
        items.append(_serialize_report(r, site, job))
    return {"items": items, "total": len(items)}


@router.get("/reports/{report_id}/export")
def export_report(
    report_id: str,
    format: str = Query(default="markdown", pattern="^(markdown|pdf|scorecard)$"),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    ws_ids = get_user_workspace_ids(db, user.id)
    rep = db.query(Report).filter(Report.id == report_id, Report.workspace_id.in_(ws_ids)).first()
    if not rep:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Report not found.")
    job = db.query(ScanJob).filter(ScanJob.id == rep.scan_job_id).first()
    site = db.query(Website).filter(Website.id == job.website_id).first() if job else None
    findings = (
        db.query(ConversionFinding)
        .filter(ConversionFinding.scan_job_id == rep.scan_job_id)
        .order_by(ConversionFinding.priority_score.desc())
        .all()
    )
    serialized = [
        {
            "title": f.title,
            "severity": f.severity,
            "confidence": f.confidence,
            "affected_page": f.affected_page,
            "location": f.location,
            "category": f.category,
            "priority_score": f.priority_score,
            "evidence": f.evidence,
            "why_it_matters": f.why_it_matters,
            "recommended_fix": f.recommended_fix,
        }
        for f in findings
    ]
    brand = rep.agency_brand_name if (rep.white_label and rep.agency_brand_name) else "LostRevenue"
    domain = site.domain if site else "website"
    scan_date = (job.completed_at or job.created_at).strftime("%Y-%m-%d") if job else ""
    score = job.overall_score or 0.0

    if format == "pdf":
        pdf_bytes = generate_pdf_report(
            title=rep.title,
            domain=domain,
            scan_date=scan_date,
            overall_score=score,
            category_scores=(job.category_scores or {}) if job else {},
            findings=serialized,
            ai_summary=job.ai_summary if job else None,
            brand_name=brand,
        )
        return Response(
            content=pdf_bytes,
            media_type="application/pdf",
            headers={"Content-Disposition": f'attachment; filename="{rep.slug}.pdf"'},
        )

    if format == "scorecard":
        key_finding = serialized[0]["title"] if serialized else "Conversion audit completed"
        svg = generate_score_card_svg(
            domain=domain,
            score=score,
            scan_date=scan_date,
            key_finding=key_finding,
            brand_name=brand,
        )
        return Response(content=svg, media_type="image/svg+xml")

    md = generate_markdown_report(
        title=rep.title,
        domain=domain,
        scan_date=scan_date,
        overall_score=score,
        category_scores=(job.category_scores or {}) if job else {},
        findings=serialized,
        ai_summary=job.ai_summary if job else None,
        brand_name=brand,
    )
    return Response(
        content=md,
        media_type="text/markdown; charset=utf-8",
        headers={"Content-Disposition": f'attachment; filename="{rep.slug}.md"'},
    )


@router.get("/public/reports/{slug}")
def get_public_report(
    slug: str,
    password: Optional[str] = Query(default=None),
    db: Session = Depends(get_db),
):
    """Unauthenticated public report endpoint. Never exposes private analytics or internal notes."""
    rep = db.query(Report).filter(Report.slug == slug, Report.is_public.is_(True)).first()
    if not rep:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Public report not found.")

    if rep.expires_at:
        exp = rep.expires_at if rep.expires_at.tzinfo else rep.expires_at.replace(tzinfo=timezone.utc)
        if exp < datetime.now(timezone.utc):
            raise HTTPException(status_code=status.HTTP_410_GONE, detail="This shared report link has expired.")

    if rep.password_hash:
        if not password or not verify_password(password, rep.password_hash):
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Password required to view this report.")

    rep.view_count += 1
    db.commit()

    job = db.query(ScanJob).filter(ScanJob.id == rep.scan_job_id).first()
    site = db.query(Website).filter(Website.id == job.website_id).first() if job else None
    findings = (
        db.query(ConversionFinding)
        .filter(ConversionFinding.scan_job_id == rep.scan_job_id)
        .order_by(ConversionFinding.priority_score.desc())
        .all()
    )

    return {
        "id": rep.id,
        "slug": rep.slug,
        "title": rep.title,
        "domain": site.domain if site else "",
        "target_url": job.target_url if job else "",
        "is_demo": site.is_demo if site else False,
        "white_label": rep.white_label,
        "brand_name": rep.agency_brand_name if (rep.white_label and rep.agency_brand_name) else "LostRevenue",
        "scan_date": (job.completed_at or job.created_at).isoformat() if job else rep.created_at.isoformat(),
        "overall_score": job.overall_score if job else 0.0,
        "score_confidence": job.score_confidence if job else "medium",
        "category_scores": (job.category_scores or {}) if job else {},
        "technical_metrics": (job.technical_metrics or {}) if job else {},
        "timeline": (job.timeline or []) if job else [],
        "ai_summary": job.ai_summary if job else None,
        "view_count": rep.view_count,
        "disclaimer": (
            "This report presents directly observed technical issues and heuristic UX findings. "
            "It does not claim measured conversion rates or actual revenue losses without business analytics."
        ),
        # Deliberately omit internal agency_note and private analytics from public responses
        "findings": [
            {
                "id": f.id,
                "affected_page": f.affected_page,
                "location": f.location,
                "category": f.category,
                "finding_type": f.finding_type,
                "title": f.title,
                "description": f.description,
                "evidence": f.evidence,
                "why_it_matters": f.why_it_matters,
                "affected_visitors": f.affected_visitors,
                "disrupted_action": f.disrupted_action,
                "recommended_fix": f.recommended_fix,
                "how_to_verify": f.how_to_verify,
                "severity": f.severity,
                "confidence": f.confidence,
                "implementation_difficulty": f.implementation_difficulty,
                "priority_score": f.priority_score,
                "suggested_priority": f.suggested_priority,
            }
            for f in findings
        ],
    }
