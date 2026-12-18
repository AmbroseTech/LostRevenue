from __future__ import annotations

import base64
import time
from datetime import datetime, timezone
from typing import Any

from sqlalchemy.orm import Session

from app.ai.analyst import generate_ai_analysis
from app.analyzers.conversion import analyze_pages
from app.core.database import SessionLocal
from app.core.storage import StorageService
from app.intelligence.scoring import calculate_conversion_health_score, compute_priority
from app.models.models import (
    ConversionFinding,
    Notification,
    PageSnapshot,
    ScanJob,
    Website,
)
from app.scanners.engine import scan_website


def initial_timeline() -> list[dict[str, str]]:
    return [
        {"step": "Website reachable & SSRF validated", "status": "pending"},
        {"step": "Desktop & mobile rendering", "status": "pending"},
        {"step": "Technical & accessibility inspection", "status": "pending"},
        {"step": "Conversion & revenue leak analysis", "status": "pending"},
        {"step": "Recommendations & report generation", "status": "pending"},
    ]


def _update_step(db: Session, job: ScanJob, index: int, status: str) -> None:
    tl = [dict(item) for item in (job.timeline or initial_timeline())]
    if 0 <= index < len(tl):
        tl[index]["status"] = status
    job.timeline = tl
    db.commit()


def execute_scan_job(scan_job_id: str, db_override: Session | None = None) -> dict[str, Any]:
    db = db_override or SessionLocal()
    owns_session = db_override is None
    storage = StorageService()
    start_ts = time.monotonic()

    try:
        job = db.query(ScanJob).filter(ScanJob.id == scan_job_id).first()
        if not job:
            return {"status": "not_found"}

        website = db.query(Website).filter(Website.id == job.website_id).first()
        if not website:
            job.status = "failed"
            job.error_message = "Associated website no longer exists."
            db.commit()
            return {"status": "failed"}

        prev = (
            db.query(ScanJob)
            .filter(
                ScanJob.website_id == website.id,
                ScanJob.id != job.id,
                ScanJob.status == "completed",
                ScanJob.overall_score.isnot(None),
            )
            .order_by(ScanJob.completed_at.desc())
            .first()
        )
        if prev:
            job.previous_score = prev.overall_score

        job.status = "running"
        job.started_at = datetime.now(timezone.utc)
        job.timeline = initial_timeline()
        db.commit()

        _update_step(db, job, 0, "processing")
        pages, component_statuses = scan_website(
            job.target_url,
            max_pages=job.max_pages,
            is_demo=website.is_demo,
        )
        _update_step(db, job, 0, "completed")
        _update_step(db, job, 1, "completed")

        _update_step(db, job, 2, "processing")
        total_load_ms = 0
        for idx, p in enumerate(pages):
            desktop_key = None
            mobile_key = None
            if p.desktop_screenshot_b64:
                desktop_key = storage.put_bytes(
                    f"screenshots/{job.id}/page_{idx}_desktop.png",
                    base64.b64decode(p.desktop_screenshot_b64),
                )
            if p.mobile_screenshot_b64:
                mobile_key = storage.put_bytes(
                    f"screenshots/{job.id}/page_{idx}_mobile.png",
                    base64.b64decode(p.mobile_screenshot_b64),
                )
            total_load_ms += p.load_time_ms or 0
            snap = PageSnapshot(
                scan_job_id=job.id,
                url=p.url,
                canonical_url=p.canonical_url,
                page_type=p.page_type,
                http_status=p.http_status,
                title=(p.extracted or {}).get("title"),
                meta_description=(p.extracted or {}).get("meta_description"),
                load_time_ms=p.load_time_ms,
                word_count=(p.extracted or {}).get("word_count", 0),
                desktop_screenshot_key=desktop_key,
                mobile_screenshot_key=mobile_key,
                extracted_data=p.extracted or {},
            )
            db.add(snap)
        db.commit()
        _update_step(db, job, 2, "completed")

        _update_step(db, job, 3, "processing")
        raw_findings = analyze_pages(pages, business_model=website.business_model)
        score_bundle = calculate_conversion_health_score(
            raw_findings,
            pages_scanned=len(pages),
            browser_rendered=(component_statuses.get("browser_rendering") == "completed"),
        )

        serialized_findings: list[dict[str, Any]] = []
        for rf in raw_findings:
            p_score, p_label = compute_priority(rf, affected_page_count=1, total_pages=len(pages))
            finding_row = ConversionFinding(
                scan_job_id=job.id,
                website_id=website.id,
                affected_page=rf.affected_page,
                location=rf.location,
                category=rf.category,
                finding_type=rf.finding_type,
                title=rf.title,
                description=rf.description,
                evidence=rf.evidence,
                why_it_matters=rf.why_it_matters,
                affected_visitors=rf.affected_visitors,
                disrupted_action=rf.disrupted_action,
                recommended_fix=rf.recommended_fix,
                how_to_verify=rf.how_to_verify,
                severity=rf.severity,
                confidence=rf.confidence,
                implementation_difficulty=rf.implementation_difficulty,
                priority_score=p_score,
                suggested_priority=p_label,
            )
            db.add(finding_row)
            serialized_findings.append(
                {
                    "title": rf.title,
                    "category": rf.category,
                    "severity": rf.severity,
                    "confidence": rf.confidence,
                    "affected_page": rf.affected_page,
                    "evidence": rf.evidence,
                    "recommended_fix": rf.recommended_fix,
                    "priority_score": p_score,
                }
            )
        db.commit()
        _update_step(db, job, 3, "completed")

        _update_step(db, job, 4, "processing")
        serialized_findings.sort(key=lambda x: x["priority_score"], reverse=True)
        ai_summary, ai_status = generate_ai_analysis(
            domain=website.domain,
            overall_score=score_bundle["overall_score"],
            findings=serialized_findings,
        )

        avg_load = int(total_load_ms / max(1, len(pages)))
        job.pages_scanned = len(pages)
        job.overall_score = score_bundle["overall_score"]
        job.score_confidence = score_bundle["confidence"]
        job.category_scores = score_bundle["category_scores"]
        job.component_statuses = component_statuses
        job.technical_metrics = {
            "pages_scanned": len(pages),
            "avg_load_time_ms": avg_load,
            "https_enabled": all((p.extracted or {}).get("is_https", False) for p in pages),
            "total_findings": len(raw_findings),
            "critical_findings": sum(1 for r in raw_findings if r.severity == "critical"),
            "high_findings": sum(1 for r in raw_findings if r.severity == "high"),
        }
        job.ai_summary = ai_summary
        job.ai_status = ai_status
        job.duration_ms = int((time.monotonic() - start_ts) * 1000)
        job.completed_at = datetime.now(timezone.utc)
        job.status = "completed"
        _update_step(db, job, 4, "completed")

        # Deduplicated notification if score dropped significantly
        if job.previous_score is not None and (job.previous_score - job.overall_score) >= 5:
            dedup_key = f"score_drop:{website.id}:{int(job.overall_score)}"
            existing_notif = db.query(Notification).filter(Notification.dedup_key == dedup_key).first()
            if not existing_notif:
                db.add(
                    Notification(
                        user_id=job.created_by,
                        title=f"Conversion Health Score dropped on {website.domain}",
                        body=f"Score moved from {job.previous_score} to {job.overall_score}/100.",
                        dedup_key=dedup_key,
                    )
                )
                db.commit()

        return {"status": "completed", "overall_score": job.overall_score}

    except Exception as exc:
        job = db.query(ScanJob).filter(ScanJob.id == scan_job_id).first()
        if job:
            job.status = "failed"
            job.error_message = str(exc)
            job.completed_at = datetime.now(timezone.utc)
            job.duration_ms = int((time.monotonic() - start_ts) * 1000)
            tl = [dict(item) for item in (job.timeline or initial_timeline())]
            for item in tl:
                if item["status"] == "processing":
                    item["status"] = "failed"
            job.timeline = tl
            db.commit()
        return {"status": "failed", "error": str(exc)}
    finally:
        if owns_session:
            db.close()
