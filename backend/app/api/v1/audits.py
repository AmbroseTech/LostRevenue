from __future__ import annotations

from typing import Optional
from urllib.parse import urlparse

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, Query, status
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, get_default_workspace, get_user_workspace_ids
from app.billing.service import record_usage
from app.core.config import get_settings
from app.core.database import get_db
from app.models.models import ConversionFinding, PageSnapshot, ScanJob, User, Website
from app.security.ssrf import SSRFError, validate_public_url
from app.workers.audit_runner import execute_scan_job, initial_timeline
from app.workers.celery_app import run_audit_task

router = APIRouter(prefix="/audits", tags=["Audits"])


class AuditCreateRequest(BaseModel):
    website_id: Optional[str] = None
    url: Optional[str] = None
    name: Optional[str] = None
    business_model: str = Field(default="saas", max_length=48)
    max_pages: int = Field(default=3, ge=1, le=20)
    crawl_depth: int = Field(default=1, ge=0, le=3)
    use_demo: bool = False


class AgencyNoteUpdate(BaseModel):
    agency_note: str = Field(max_length=2000)


def _serialize_job(job: ScanJob, website: Website | None = None) -> dict:
    return {
        "id": job.id,
        "website_id": job.website_id,
        "website_name": website.name if website else job.target_url,
        "domain": website.domain if website else (urlparse(job.target_url).hostname or ""),
        "business_model": website.business_model if website else "saas",
        "is_demo": website.is_demo if website else False,
        "target_url": job.target_url,
        "status": job.status,
        "max_pages": job.max_pages,
        "pages_scanned": job.pages_scanned,
        "overall_score": job.overall_score,
        "previous_score": job.previous_score,
        "score_delta": round(job.overall_score - job.previous_score, 1)
        if (job.overall_score is not None and job.previous_score is not None)
        else None,
        "score_confidence": job.score_confidence,
        "category_scores": job.category_scores or {},
        "timeline": job.timeline or [],
        "component_statuses": job.component_statuses or {},
        "technical_metrics": job.technical_metrics or {},
        "ai_summary": job.ai_summary,
        "ai_status": job.ai_status,
        "error_message": job.error_message,
        "duration_ms": job.duration_ms,
        "created_at": job.created_at.isoformat(),
        "completed_at": job.completed_at.isoformat() if job.completed_at else None,
    }


def _serialize_finding(f: ConversionFinding) -> dict:
    return {
        "id": f.id,
        "scan_job_id": f.scan_job_id,
        "website_id": f.website_id,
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
        "agency_note": f.agency_note,
    }


@router.get("/overview")
def dashboard_overview(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    ws_ids = get_user_workspace_ids(db, user.id)
    websites = db.query(Website).filter(Website.workspace_id.in_(ws_ids)).all()
    jobs = db.query(ScanJob).filter(ScanJob.workspace_id.in_(ws_ids)).order_by(ScanJob.created_at.desc()).all()
    completed = [j for j in jobs if j.status == "completed" and j.overall_score is not None]
    avg_score = round(sum(j.overall_score for j in completed) / len(completed), 1) if completed else None

    job_ids = [j.id for j in completed[:20]]
    findings = (
        db.query(ConversionFinding)
        .filter(ConversionFinding.scan_job_id.in_(job_ids))
        .order_by(ConversionFinding.priority_score.desc())
        .all()
        if job_ids
        else []
    )
    critical_count = sum(1 for f in findings if f.severity == "critical")
    high_count = sum(1 for f in findings if f.severity == "high")

    site_map = {s.id: s for s in websites}
    score_trend = [
        {
            "date": j.created_at.strftime("%b %d"),
            "score": j.overall_score,
            "domain": site_map[j.website_id].domain if j.website_id in site_map else j.target_url,
        }
        for j in reversed(completed[:12])
    ]

    return {
        "websites_monitored": len(websites),
        "total_scans": len(jobs),
        "completed_scans": len(completed),
        "average_conversion_score": avg_score,
        "critical_findings": critical_count,
        "high_priority_findings": high_count,
        "score_trend": score_trend,
        "recent_audits": [_serialize_job(j, site_map.get(j.website_id)) for j in jobs[:6]],
        "top_findings": [_serialize_finding(f) for f in findings[:6]],
    }


@router.post("", status_code=status.HTTP_202_ACCEPTED)
def create_audit(
    payload: AuditCreateRequest,
    background_tasks: BackgroundTasks,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    ws_ids = get_user_workspace_ids(db, user.id)
    site: Website | None = None

    if payload.website_id:
        site = db.query(Website).filter(Website.id == payload.website_id, Website.workspace_id.in_(ws_ids)).first()
        if not site:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Website not found.")
    elif payload.use_demo:
        ws = get_default_workspace(db, user)
        site = db.query(Website).filter(Website.workspace_id == ws.id, Website.is_demo.is_(True)).first()
        if not site:
            site = Website(
                workspace_id=ws.id,
                owner_id=user.id,
                name="Acme Cloud (Demo Website)",
                url="https://demo.lostrevenue.local",
                domain="demo.lostrevenue.local",
                business_model="saas",
                is_demo=True,
            )
            db.add(site)
            db.commit()
            db.refresh(site)
    elif payload.url:
        raw_url = payload.url.strip()
        if not raw_url.startswith(("http://", "https://")):
            raw_url = f"https://{raw_url}"
        try:
            validated = validate_public_url(raw_url, resolve_dns=True)
        except SSRFError as exc:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc))

        ws = get_default_workspace(db, user)
        domain = (urlparse(validated).hostname or "").lower()
        site = db.query(Website).filter(Website.workspace_id == ws.id, Website.url == validated).first()
        if not site:
            site = Website(
                workspace_id=ws.id,
                owner_id=user.id,
                name=(payload.name or domain).strip(),
                url=validated,
                domain=domain,
                business_model=payload.business_model,
            )
            db.add(site)
            db.commit()
            db.refresh(site)
    else:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Provide either website_id, url, or use_demo=true.")

    job = ScanJob(
        website_id=site.id,
        workspace_id=site.workspace_id,
        created_by=user.id,
        target_url=site.url,
        status="queued",
        max_pages=payload.max_pages,
        crawl_depth=payload.crawl_depth,
        timeline=initial_timeline(),
    )
    db.add(job)
    db.commit()
    db.refresh(job)

    record_usage(db, user.id, "audit_run")

    settings = get_settings()
    if settings.USE_CELERY:
        run_audit_task.delay(job.id)
    else:
        background_tasks.add_task(execute_scan_job, job.id)

    return _serialize_job(job, site)


@router.get("")
def list_audits(
    website_id: Optional[str] = Query(default=None),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    ws_ids = get_user_workspace_ids(db, user.id)
    q = db.query(ScanJob).filter(ScanJob.workspace_id.in_(ws_ids))
    if website_id:
        q = q.filter(ScanJob.website_id == website_id)
    jobs = q.order_by(ScanJob.created_at.desc()).limit(100).all()
    sites = {s.id: s for s in db.query(Website).filter(Website.workspace_id.in_(ws_ids)).all()}
    return {"items": [_serialize_job(j, sites.get(j.website_id)) for j in jobs], "total": len(jobs)}


@router.get("/findings/all")
def list_all_findings(
    severity: Optional[str] = Query(default=None),
    category: Optional[str] = Query(default=None),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    ws_ids = get_user_workspace_ids(db, user.id)
    job_ids = [r[0] for r in db.query(ScanJob.id).filter(ScanJob.workspace_id.in_(ws_ids)).all()]
    if not job_ids:
        return {"items": [], "total": 0}
    q = db.query(ConversionFinding).filter(ConversionFinding.scan_job_id.in_(job_ids))
    if severity:
        q = q.filter(ConversionFinding.severity == severity)
    if category:
        q = q.filter(ConversionFinding.category == category)
    rows = q.order_by(ConversionFinding.priority_score.desc()).limit(200).all()
    return {"items": [_serialize_finding(r) for r in rows], "total": len(rows)}


@router.get("/{audit_id}")
def get_audit(audit_id: str, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    ws_ids = get_user_workspace_ids(db, user.id)
    job = db.query(ScanJob).filter(ScanJob.id == audit_id, ScanJob.workspace_id.in_(ws_ids)).first()
    if not job:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Audit not found.")
    site = db.query(Website).filter(Website.id == job.website_id).first()
    findings = (
        db.query(ConversionFinding)
        .filter(ConversionFinding.scan_job_id == job.id)
        .order_by(ConversionFinding.priority_score.desc())
        .all()
    )
    pages = db.query(PageSnapshot).filter(PageSnapshot.scan_job_id == job.id).all()
    data = _serialize_job(job, site)
    data["findings"] = [_serialize_finding(f) for f in findings]
    data["pages"] = [
        {
            "id": p.id,
            "url": p.url,
            "page_type": p.page_type,
            "http_status": p.http_status,
            "title": p.title,
            "load_time_ms": p.load_time_ms,
            "word_count": p.word_count,
            "has_desktop_screenshot": bool(p.desktop_screenshot_key),
            "has_mobile_screenshot": bool(p.mobile_screenshot_key),
        }
        for p in pages
    ]
    return data


@router.get("/{audit_id}/status")
def get_audit_status(audit_id: str, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    ws_ids = get_user_workspace_ids(db, user.id)
    job = db.query(ScanJob).filter(ScanJob.id == audit_id, ScanJob.workspace_id.in_(ws_ids)).first()
    if not job:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Audit not found.")
    return {
        "id": job.id,
        "status": job.status,
        "timeline": job.timeline or [],
        "overall_score": job.overall_score,
        "error_message": job.error_message,
    }


@router.get("/{audit_id}/findings")
def get_audit_findings(audit_id: str, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    ws_ids = get_user_workspace_ids(db, user.id)
    job = db.query(ScanJob).filter(ScanJob.id == audit_id, ScanJob.workspace_id.in_(ws_ids)).first()
    if not job:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Audit not found.")
    rows = (
        db.query(ConversionFinding)
        .filter(ConversionFinding.scan_job_id == job.id)
        .order_by(ConversionFinding.priority_score.desc())
        .all()
    )
    return {"items": [_serialize_finding(r) for r in rows], "total": len(rows)}


@router.get("/{audit_id}/recommendations")
def get_audit_recommendations(audit_id: str, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    ws_ids = get_user_workspace_ids(db, user.id)
    job = db.query(ScanJob).filter(ScanJob.id == audit_id, ScanJob.workspace_id.in_(ws_ids)).first()
    if not job:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Audit not found.")
    return {
        "audit_id": job.id,
        "ai_status": job.ai_status,
        "recommendations": job.ai_summary or {},
    }


@router.patch("/findings/{finding_id}/note")
def update_finding_note(
    finding_id: str,
    payload: AgencyNoteUpdate,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    ws_ids = get_user_workspace_ids(db, user.id)
    finding = db.query(ConversionFinding).filter(ConversionFinding.id == finding_id).first()
    if not finding:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Finding not found.")
    job = db.query(ScanJob).filter(ScanJob.id == finding.scan_job_id, ScanJob.workspace_id.in_(ws_ids)).first()
    if not job:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Access denied.")
    finding.agency_note = payload.agency_note.strip()
    db.commit()
    return _serialize_finding(finding)
