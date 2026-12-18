from __future__ import annotations

from celery import Celery

from app.core.config import get_settings

settings = get_settings()

celery_app = Celery(
    "lostrevenue",
    broker=settings.CELERY_BROKER_URL,
    backend=settings.CELERY_RESULT_BACKEND,
)

celery_app.conf.update(
    task_serializer="json",
    result_serializer="json",
    accept_content=["json"],
    task_acks_late=True,
    task_time_limit=180,
    task_soft_time_limit=150,
    worker_prefetch_multiplier=1,
    task_routes={
        "app.workers.celery_app.run_audit_task": {"queue": "audits"},
        "app.workers.celery_app.run_monitoring_task": {"queue": "monitoring"},
    },
)


@celery_app.task(bind=True, max_retries=2, default_retry_delay=15)
def run_audit_task(self, scan_job_id: str) -> dict:
    from app.workers.audit_runner import execute_scan_job

    try:
        return execute_scan_job(scan_job_id)
    except Exception as exc:
        raise self.retry(exc=exc)
