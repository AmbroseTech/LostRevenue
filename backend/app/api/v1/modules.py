from __future__ import annotations

import csv
import hashlib
import io
import json
import secrets
from datetime import datetime, timezone
from typing import Optional

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile, status
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.analyzers.conversion import analyze_pages
from app.api.deps import get_current_user, get_default_workspace, get_user_workspace_ids, require_admin
from app.core.database import get_db
from app.core.storage import StorageService
from app.intelligence.scoring import calculate_conversion_health_score
from app.models.models import (
    AnalyticsImport,
    AnalyticsRecord,
    AuditLog,
    Competitor,
    Experiment,
    MonitoringRule,
    Notification,
    ReferralCode,
    ScanJob,
    Subscription,
    User,
    Website,
    Workspace,
    WorkspaceMember,
)
from app.revenue.calculator import calculate_experiment_significance
from app.scanners.engine import scan_website
from app.security.ssrf import SSRFError, validate_public_url

router = APIRouter(tags=["Platform Modules"])


# ---------------- COMPETITORS ----------------
class CompetitorCreate(BaseModel):
    website_id: str
    name: str = Field(min_length=1, max_length=150)
    url: str = Field(min_length=4, max_length=2048)


@router.post("/competitors", status_code=status.HTTP_201_CREATED)
def add_competitor(payload: CompetitorCreate, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    ws_ids = get_user_workspace_ids(db, user.id)
    site = db.query(Website).filter(Website.id == payload.website_id, Website.workspace_id.in_(ws_ids)).first()
    if not site:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Website not found.")

    raw_url = payload.url.strip()
    if not raw_url.startswith(("http://", "https://")):
        raw_url = f"https://{raw_url}"
    try:
        validated = validate_public_url(raw_url, resolve_dns=True)
    except SSRFError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc))

    comp = Competitor(workspace_id=site.workspace_id, website_id=site.id, name=payload.name.strip(), url=validated)
    db.add(comp)
    db.commit()
    db.refresh(comp)
    return {"id": comp.id, "website_id": comp.website_id, "name": comp.name, "url": comp.url, "last_score": comp.last_score}


@router.get("/competitors")
def list_competitors(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    ws_ids = get_user_workspace_ids(db, user.id)
    rows = db.query(Competitor).filter(Competitor.workspace_id.in_(ws_ids)).order_by(Competitor.created_at.desc()).all()
    return {
        "items": [
            {
                "id": c.id,
                "website_id": c.website_id,
                "name": c.name,
                "url": c.url,
                "last_score": c.last_score,
                "comparison_data": c.comparison_data,
                "last_scanned_at": c.last_scanned_at.isoformat() if c.last_scanned_at else None,
            }
            for c in rows
        ]
    }


@router.post("/competitors/{competitor_id}/scan")
def scan_competitor(competitor_id: str, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    ws_ids = get_user_workspace_ids(db, user.id)
    comp = db.query(Competitor).filter(Competitor.id == competitor_id, Competitor.workspace_id.in_(ws_ids)).first()
    if not comp:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Competitor not found.")

    try:
        pages, statuses = scan_website(comp.url, max_pages=1)
        findings = analyze_pages(pages)
        score = calculate_conversion_health_score(
            findings,
            pages_scanned=len(pages),
            browser_rendered=(statuses.get("browser_rendering") == "completed"),
        )
    except Exception as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=f"Competitor scan failed: {exc}")

    ext = pages[0].extracted if pages else {}
    comp.last_score = score["overall_score"]
    comp.last_scanned_at = datetime.now(timezone.utc)
    comp.comparison_data = {
        "headline": ((ext.get("headings") or {}).get("h1") or [""])[0],
        "cta_count": len(ext.get("ctas") or []),
        "trust_signals": ext.get("trust_signals") or {},
        "pricing_signals": ext.get("pricing_signals") or {},
        "load_time_ms": ext.get("load_time_ms", 0),
        "category_scores": score["category_scores"],
        "disclaimer": "Public page comparison only. Never infers private competitor conversion rates.",
    }
    db.commit()
    return {
        "id": comp.id,
        "name": comp.name,
        "last_score": comp.last_score,
        "comparison_data": comp.comparison_data,
    }


# ---------------- MONITORING ----------------
class MonitoringRuleCreate(BaseModel):
    website_id: str
    frequency: str = Field(default="weekly", pattern="^(daily|weekly|monthly)$")
    alert_on_score_drop: int = Field(default=5, ge=1, le=50)
    alert_on_broken_links: bool = True


@router.post("/monitoring/rules", status_code=status.HTTP_201_CREATED)
def create_monitoring_rule(payload: MonitoringRuleCreate, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    ws_ids = get_user_workspace_ids(db, user.id)
    site = db.query(Website).filter(Website.id == payload.website_id, Website.workspace_id.in_(ws_ids)).first()
    if not site:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Website not found.")
    rule = MonitoringRule(
        workspace_id=site.workspace_id,
        website_id=site.id,
        frequency=payload.frequency,
        alert_on_score_drop=payload.alert_on_score_drop,
        alert_on_broken_links=payload.alert_on_broken_links,
    )
    db.add(rule)
    db.commit()
    db.refresh(rule)
    return {
        "id": rule.id,
        "website_id": rule.website_id,
        "website_domain": site.domain,
        "frequency": rule.frequency,
        "alert_on_score_drop": rule.alert_on_score_drop,
        "is_active": rule.is_active,
    }


@router.get("/monitoring/rules")
def list_monitoring_rules(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    ws_ids = get_user_workspace_ids(db, user.id)
    rules = db.query(MonitoringRule).filter(MonitoringRule.workspace_id.in_(ws_ids)).all()
    sites = {s.id: s.domain for s in db.query(Website).filter(Website.workspace_id.in_(ws_ids)).all()}
    return {
        "items": [
            {
                "id": r.id,
                "website_id": r.website_id,
                "website_domain": sites.get(r.website_id, ""),
                "frequency": r.frequency,
                "alert_on_score_drop": r.alert_on_score_drop,
                "alert_on_broken_links": r.alert_on_broken_links,
                "is_active": r.is_active,
                "last_run_at": r.last_run_at.isoformat() if r.last_run_at else None,
            }
            for r in rules
        ]
    }


@router.delete("/monitoring/rules/{rule_id}")
def delete_monitoring_rule(rule_id: str, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    ws_ids = get_user_workspace_ids(db, user.id)
    rule = db.query(MonitoringRule).filter(MonitoringRule.id == rule_id, MonitoringRule.workspace_id.in_(ws_ids)).first()
    if not rule:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Monitoring rule not found.")
    db.delete(rule)
    db.commit()
    return {"message": "Monitoring rule removed."}


# ---------------- ANALYTICS INGESTION ----------------
class ManualAnalyticsRow(BaseModel):
    period_label: str
    page_path: str = "/"
    traffic_source: str = "direct"
    device_category: str = "desktop"
    sessions: int = Field(ge=0)
    conversions: int = Field(ge=0)
    revenue: float = Field(ge=0.0)


class ManualAnalyticsImportRequest(BaseModel):
    website_id: Optional[str] = None
    rows: list[ManualAnalyticsRow] = Field(min_length=1)


def _ingest_analytics_rows(
    db: Session,
    workspace_id: str,
    website_id: Optional[str],
    source_type: str,
    filename: Optional[str],
    raw_bytes: bytes,
    rows: list[dict],
) -> dict:
    content_hash = hashlib.sha256(raw_bytes).hexdigest()
    dup = (
        db.query(AnalyticsImport)
        .filter(AnalyticsImport.workspace_id == workspace_id, AnalyticsImport.content_hash == content_hash)
        .first()
    )
    if dup:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Duplicate analytics dataset already imported.")

    total_sessions = sum(int(r["sessions"]) for r in rows)
    total_conversions = sum(int(r["conversions"]) for r in rows)
    total_revenue = round(sum(float(r["revenue"]) for r in rows), 2)
    conv_rate = round((total_conversions / total_sessions) * 100.0, 2) if total_sessions > 0 else 0.0
    rpv = round(total_revenue / total_sessions, 2) if total_sessions > 0 else 0.0

    imp = AnalyticsImport(
        workspace_id=workspace_id,
        website_id=website_id,
        source_type=source_type,
        filename=filename,
        content_hash=content_hash,
        row_count=len(rows),
        summary_metrics={
            "total_sessions": total_sessions,
            "total_conversions": total_conversions,
            "total_revenue_usd": total_revenue,
            "conversion_rate_pct": conv_rate,
            "revenue_per_session_usd": rpv,
        },
    )
    db.add(imp)
    db.flush()

    for r in rows:
        db.add(
            AnalyticsRecord(
                import_id=imp.id,
                workspace_id=workspace_id,
                period_label=str(r.get("period_label") or "Period"),
                page_path=str(r.get("page_path") or "/"),
                traffic_source=str(r.get("traffic_source") or "direct"),
                device_category=str(r.get("device_category") or "desktop"),
                sessions=int(r["sessions"]),
                conversions=int(r["conversions"]),
                revenue=float(r["revenue"]),
            )
        )
    db.commit()
    return {"id": imp.id, "row_count": imp.row_count, "summary_metrics": imp.summary_metrics}


@router.post("/analytics/import", status_code=status.HTTP_201_CREATED)
async def import_analytics_file(
    file: UploadFile = File(...),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    raw = await file.read()
    if len(raw) > 5 * 1024 * 1024:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="File exceeds 5MB limit.")

    fname = (file.filename or "upload.csv").lower()
    rows: list[dict] = []
    if fname.endswith(".json"):
        try:
            data = json.loads(raw.decode("utf-8"))
            if not isinstance(data, list):
                raise ValueError("JSON root must be an array of records.")
            rows = data
        except Exception as exc:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=f"Invalid JSON: {exc}")
        source_type = "json"
    else:
        try:
            reader = csv.DictReader(io.StringIO(raw.decode("utf-8")))
            required = {"sessions", "conversions", "revenue"}
            if not reader.fieldnames or not required.issubset({c.strip().lower() for c in reader.fieldnames}):
                raise ValueError("CSV must contain headers: sessions, conversions, revenue.")
            for line in reader:
                norm = {k.strip().lower(): v for k, v in line.items() if k}
                rows.append(
                    {
                        "period_label": norm.get("period_label") or norm.get("date") or "Period",
                        "page_path": norm.get("page_path") or norm.get("page") or "/",
                        "traffic_source": norm.get("traffic_source") or norm.get("source") or "direct",
                        "device_category": norm.get("device_category") or norm.get("device") or "desktop",
                        "sessions": int(float(norm["sessions"])),
                        "conversions": int(float(norm["conversions"])),
                        "revenue": float(norm["revenue"]),
                    }
                )
        except Exception as exc:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=f"Invalid CSV: {exc}")
        source_type = "csv"

    if not rows:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Uploaded dataset has no rows.")

    ws = get_default_workspace(db, user)
    return _ingest_analytics_rows(db, ws.id, None, source_type, file.filename, raw, rows)


@router.post("/analytics/manual", status_code=status.HTTP_201_CREATED)
def import_analytics_manual(
    payload: ManualAnalyticsImportRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    ws = get_default_workspace(db, user)
    rows = [r.model_dump() for r in payload.rows]
    raw = json.dumps(rows, sort_keys=True).encode("utf-8")
    return _ingest_analytics_rows(db, ws.id, payload.website_id, "manual", None, raw, rows)


@router.get("/analytics")
def get_analytics_overview(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    ws_ids = get_user_workspace_ids(db, user.id)
    imports = db.query(AnalyticsImport).filter(AnalyticsImport.workspace_id.in_(ws_ids)).order_by(AnalyticsImport.created_at.desc()).all()
    records = db.query(AnalyticsRecord).filter(AnalyticsRecord.workspace_id.in_(ws_ids)).all()

    total_sessions = sum(r.sessions for r in records)
    total_conversions = sum(r.conversions for r in records)
    total_revenue = round(sum(r.revenue for r in records), 2)
    by_device: dict[str, dict] = {}
    for r in records:
        d = by_device.setdefault(r.device_category, {"device": r.device_category, "sessions": 0, "conversions": 0, "revenue": 0.0})
        d["sessions"] += r.sessions
        d["conversions"] += r.conversions
        d["revenue"] = round(d["revenue"] + r.revenue, 2)

    for d in by_device.values():
        d["conversion_rate_pct"] = round((d["conversions"] / d["sessions"]) * 100.0, 2) if d["sessions"] else 0.0

    return {
        "summary": {
            "total_sessions": total_sessions,
            "total_conversions": total_conversions,
            "total_revenue_usd": total_revenue,
            "conversion_rate_pct": round((total_conversions / total_sessions) * 100.0, 2) if total_sessions else 0.0,
            "revenue_per_session_usd": round(total_revenue / total_sessions, 2) if total_sessions else 0.0,
        },
        "by_device": list(by_device.values()),
        "imports": [
            {
                "id": i.id,
                "source_type": i.source_type,
                "filename": i.filename,
                "row_count": i.row_count,
                "summary_metrics": i.summary_metrics,
                "created_at": i.created_at.isoformat(),
            }
            for i in imports
        ],
    }


# ---------------- EXPERIMENTS LAB ----------------
class ExperimentCreate(BaseModel):
    name: str = Field(min_length=2, max_length=200)
    hypothesis: str = Field(min_length=5)
    problem_addressed: str = ""
    original_version: str = ""
    proposed_version: str = ""
    success_metric: str = "Conversion rate"
    website_id: Optional[str] = None
    finding_id: Optional[str] = None


class ExperimentResultsUpdate(BaseModel):
    status: Optional[str] = Field(default=None, pattern="^(draft|planned|running|completed|cancelled)$")
    control_visitors: int = Field(ge=0)
    control_conversions: int = Field(ge=0)
    variant_visitors: int = Field(ge=0)
    variant_conversions: int = Field(ge=0)
    conclusion: Optional[str] = None


def _serialize_experiment(e: Experiment) -> dict:
    return {
        "id": e.id,
        "name": e.name,
        "hypothesis": e.hypothesis,
        "problem_addressed": e.problem_addressed,
        "original_version": e.original_version,
        "proposed_version": e.proposed_version,
        "success_metric": e.success_metric,
        "status": e.status,
        "control_visitors": e.control_visitors,
        "control_conversions": e.control_conversions,
        "variant_visitors": e.variant_visitors,
        "variant_conversions": e.variant_conversions,
        "statistics": e.statistics,
        "conclusion": e.conclusion,
        "created_at": e.created_at.isoformat(),
    }


@router.post("/experiments", status_code=status.HTTP_201_CREATED)
def create_experiment(payload: ExperimentCreate, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    ws = get_default_workspace(db, user)
    exp = Experiment(
        workspace_id=ws.id,
        website_id=payload.website_id,
        finding_id=payload.finding_id,
        name=payload.name.strip(),
        hypothesis=payload.hypothesis.strip(),
        problem_addressed=payload.problem_addressed,
        original_version=payload.original_version,
        proposed_version=payload.proposed_version,
        success_metric=payload.success_metric,
        status="planned",
    )
    db.add(exp)
    db.commit()
    db.refresh(exp)
    return _serialize_experiment(exp)


@router.get("/experiments")
def list_experiments(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    ws_ids = get_user_workspace_ids(db, user.id)
    rows = db.query(Experiment).filter(Experiment.workspace_id.in_(ws_ids)).order_by(Experiment.created_at.desc()).all()
    return {"items": [_serialize_experiment(e) for e in rows]}


@router.post("/experiments/{experiment_id}/results")
def record_experiment_results(
    experiment_id: str,
    payload: ExperimentResultsUpdate,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    ws_ids = get_user_workspace_ids(db, user.id)
    exp = db.query(Experiment).filter(Experiment.id == experiment_id, Experiment.workspace_id.in_(ws_ids)).first()
    if not exp:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Experiment not found.")

    if payload.control_conversions > payload.control_visitors or payload.variant_conversions > payload.variant_visitors:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Conversions cannot exceed visitors.")

    exp.control_visitors = payload.control_visitors
    exp.control_conversions = payload.control_conversions
    exp.variant_visitors = payload.variant_visitors
    exp.variant_conversions = payload.variant_conversions
    if payload.status:
        exp.status = payload.status
    if payload.conclusion is not None:
        exp.conclusion = payload.conclusion
    exp.statistics = calculate_experiment_significance(
        payload.control_visitors,
        payload.control_conversions,
        payload.variant_visitors,
        payload.variant_conversions,
    )
    db.commit()
    db.refresh(exp)
    return _serialize_experiment(exp)


# ---------------- WORKSPACES & REFERRALS & NOTIFICATIONS ----------------
class WorkspaceCreate(BaseModel):
    name: str = Field(min_length=2, max_length=150)
    workspace_type: str = Field(default="agency", pattern="^(personal|agency|team)$")
    brand_name: Optional[str] = Field(default=None, max_length=150)
    brand_color: Optional[str] = Field(default=None, max_length=32)


@router.get("/workspaces")
def list_workspaces(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    ws_ids = get_user_workspace_ids(db, user.id)
    rows = db.query(Workspace).filter(Workspace.id.in_(ws_ids)).all()
    return {
        "items": [
            {
                "id": w.id,
                "name": w.name,
                "slug": w.slug,
                "workspace_type": w.workspace_type,
                "brand_name": w.brand_name,
                "brand_color": w.brand_color,
                "member_count": db.query(WorkspaceMember).filter(WorkspaceMember.workspace_id == w.id).count(),
            }
            for w in rows
        ]
    }


@router.post("/workspaces", status_code=status.HTTP_201_CREATED)
def create_workspace(payload: WorkspaceCreate, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    ws = Workspace(
        name=payload.name.strip(),
        slug=f"ws-{secrets.token_hex(4)}",
        owner_id=user.id,
        workspace_type=payload.workspace_type,
        brand_name=payload.brand_name,
        brand_color=payload.brand_color,
    )
    db.add(ws)
    db.flush()
    db.add(WorkspaceMember(workspace_id=ws.id, user_id=user.id, role="owner"))
    db.commit()
    db.refresh(ws)
    return {"id": ws.id, "name": ws.name, "slug": ws.slug, "workspace_type": ws.workspace_type, "brand_name": ws.brand_name}


@router.get("/notifications")
def list_notifications(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    rows = db.query(Notification).filter(Notification.user_id == user.id).order_by(Notification.created_at.desc()).limit(50).all()
    return {
        "items": [
            {"id": n.id, "title": n.title, "body": n.body, "is_read": n.is_read, "created_at": n.created_at.isoformat()}
            for n in rows
        ]
    }


@router.post("/notifications/{notification_id}/read")
def mark_notification_read(notification_id: str, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    n = db.query(Notification).filter(Notification.id == notification_id, Notification.user_id == user.id).first()
    if not n:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Notification not found.")
    n.is_read = True
    db.commit()
    return {"id": n.id, "is_read": True}


@router.get("/referrals/me")
def my_referral(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    ref = db.query(ReferralCode).filter(ReferralCode.user_id == user.id).first()
    if not ref:
        ref = ReferralCode(user_id=user.id, code=f"LR-{secrets.token_hex(4).upper()}")
        db.add(ref)
        db.commit()
        db.refresh(ref)
    return {"code": ref.code, "signups_count": ref.signups_count, "conversions_count": ref.conversions_count}


# ---------------- ADMIN ----------------
@router.get("/admin/overview")
def admin_overview(_admin: User = Depends(require_admin), db: Session = Depends(get_db)):
    storage = StorageService()
    total_jobs = db.query(ScanJob).count()
    completed = db.query(ScanJob).filter(ScanJob.status == "completed").count()
    failed = db.query(ScanJob).filter(ScanJob.status == "failed").count()
    return {
        "total_users": db.query(User).filter(User.deleted_at.is_(None)).count(),
        "active_subscriptions": db.query(Subscription).filter(Subscription.status == "active").count(),
        "websites_registered": db.query(Website).count(),
        "total_audits": total_jobs,
        "successful_scans": completed,
        "failed_scans": failed,
        "storage_usage_bytes": storage.total_usage_bytes(),
    }


@router.get("/admin/jobs")
def admin_jobs(_admin: User = Depends(require_admin), db: Session = Depends(get_db)):
    rows = db.query(ScanJob).order_by(ScanJob.created_at.desc()).limit(50).all()
    return {
        "items": [
            {
                "id": j.id,
                "target_url": j.target_url,
                "status": j.status,
                "overall_score": j.overall_score,
                "duration_ms": j.duration_ms,
                "error_message": j.error_message,
                "created_at": j.created_at.isoformat(),
            }
            for j in rows
        ]
    }


@router.get("/admin/system-health")
def admin_system_health(_admin: User = Depends(require_admin), db: Session = Depends(get_db)):
    return {
        "database": "healthy",
        "api": "healthy",
        "audit_logs_count": db.query(AuditLog).count(),
    }
