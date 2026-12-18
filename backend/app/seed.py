from __future__ import annotations

from sqlalchemy.orm import Session

from app.billing.service import seed_subscription_plans
from app.core.security import hash_password
from app.models.models import Report, ScanJob, Subscription, User, Website, Workspace, WorkspaceMember
from app.workers.audit_runner import execute_scan_job, initial_timeline

DEMO_REPORT_SLUG = "acme-cloud-demo"


def seed_initial_data(db: Session) -> None:
    """Idempotently seed subscription plans and the clearly labelled local demonstration audit report."""
    seed_subscription_plans(db)

    demo_report = db.query(Report).filter(Report.slug == DEMO_REPORT_SLUG).first()
    if demo_report:
        return

    demo_user = db.query(User).filter(User.email == "demo@lostrevenue.local").first()
    if not demo_user:
        demo_user = User(
            email="demo@lostrevenue.local",
            full_name="LostRevenue Demo",
            password_hash=hash_password("DemoOnly-NotForLogin-98765!"),
            company_name="LostRevenue Showcase",
            role="agency",
            is_active=True,
            is_verified=True,
        )
        db.add(demo_user)
        db.flush()

        db.add(Subscription(user_id=demo_user.id, plan_code="agency", status="active", billing_mode="development"))

    ws = db.query(Workspace).filter(Workspace.slug == "demo-showcase").first()
    if not ws:
        ws = Workspace(
            name="Demonstration Showcase",
            slug="demo-showcase",
            owner_id=demo_user.id,
            workspace_type="agency",
            brand_name="LostRevenue",
        )
        db.add(ws)
        db.flush()
        db.add(WorkspaceMember(workspace_id=ws.id, user_id=demo_user.id, role="owner"))

    site = db.query(Website).filter(Website.domain == "demo.lostrevenue.local", Website.is_demo.is_(True)).first()
    if not site:
        site = Website(
            workspace_id=ws.id,
            owner_id=demo_user.id,
            name="Acme Cloud (Local Demonstration Website)",
            url="https://demo.lostrevenue.local",
            domain="demo.lostrevenue.local",
            business_model="saas",
            is_demo=True,
        )
        db.add(site)
        db.flush()

    job = ScanJob(
        website_id=site.id,
        workspace_id=ws.id,
        created_by=demo_user.id,
        target_url=site.url,
        status="queued",
        max_pages=1,
        crawl_depth=0,
        timeline=initial_timeline(),
    )
    db.add(job)
    db.commit()
    db.refresh(job)

    execute_scan_job(job.id, db_override=db)

    rep = Report(
        workspace_id=ws.id,
        scan_job_id=job.id,
        created_by=demo_user.id,
        title="Conversion Opportunity Report — Acme Cloud (Demo)",
        slug=DEMO_REPORT_SLUG,
        is_public=True,
        white_label=False,
    )
    db.add(rep)
    db.commit()
