"""
Celery tasks dedicated to running scheduled automation sessions.
"""
from __future__ import annotations

from typing import List, Dict

from loguru import logger

from app.celery_app import celery_app
from app.core.database import SessionLocal
from app.models.job_search_session import JobSearchSession
from app.models.user import User
from app.services.automation import AutomationService


@celery_app.task(name="automation.run_due_sessions")
def run_due_automation_sessions(per_source_limit: int = 25) -> List[Dict]:
    db = SessionLocal()
    try:
        service = AutomationService(db)
        users = (
            db.query(User)
            .join(JobSearchSession, JobSearchSession.user_id == User.id)
            .filter(JobSearchSession.automation_enabled.is_(True))
            .distinct()
            .all()
        )
        summary: List[Dict] = []
        for user in users:
            results = service.run_due_sessions(user=user, per_source_limit=per_source_limit)
            for session_id, status in results:
                summary.append({"user_id": user.id, "session_id": session_id, "status": status})
        return summary
    except Exception as exc:  # noqa: BLE001
        logger.exception("Failed to run automation sessions via Celery: %s", exc)
        raise
    finally:
        db.close()

