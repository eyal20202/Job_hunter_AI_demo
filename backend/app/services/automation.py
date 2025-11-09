"""
Job search automation service: schedules recurring searches and triggers scraping workers.
"""
from __future__ import annotations

from datetime import datetime, timedelta
from typing import Iterable, List, Optional, Tuple

from loguru import logger
from sqlalchemy.orm import Session

from app.core.search_config import JOB_SEARCH_CONFIG
from app.models.job_search_session import JobSearchSession
from app.services.live_job_search import LiveJobSearchService
from app.models.user import User


class AutomationService:
    """High-level orchestration for scheduled/autonomous job searches."""

    def __init__(self, db: Session):
        self.db = db
        self.live_search = LiveJobSearchService(db)
        self.defaults = JOB_SEARCH_CONFIG.automation
        self.application_defaults = JOB_SEARCH_CONFIG.application

    def create_session(
        self,
        user: User,
        sources: Optional[Iterable[str]] = None,
        keywords: Optional[List[str]] = None,
        schedule: Optional[dict] = None,
        min_match_score: Optional[int] = None,
        automation_enabled: Optional[bool] = None,
    ) -> JobSearchSession:
        normalized_schedule = self._normalize_schedule(schedule)
        normalized_schedule["first_run_immediate"] = normalized_schedule.get(
            "first_run_immediate", self.defaults.run_on_startup
        )
        next_run_at, normalized_schedule = self._calculate_next_run(normalized_schedule, datetime.utcnow())

        session = JobSearchSession(
            user_id=user.id if user else None,
            status="pending",
            sources=list(sources or JOB_SEARCH_CONFIG.platforms),
            keywords=keywords or [],
            schedule=normalized_schedule,
            min_match_score=min_match_score or self.application_defaults.min_match_score,
            automation_enabled=automation_enabled if automation_enabled is not None else self.defaults.enabled,
            max_applications_per_run=self.application_defaults.max_applications_per_run,
            next_run_at=next_run_at,
        )
        self.db.add(session)
        self.db.commit()
        self.db.refresh(session)
        return session

    def run_session(self, user: User, session_id: int, per_source_limit: int = 25):
        session = self.db.query(JobSearchSession).filter(JobSearchSession.id == session_id).first()
        if not session:
            raise ValueError(f"Session {session_id} not found")
        session.status = "running"
        session.started_at = datetime.utcnow()
        self.db.commit()

        try:
            result = self.live_search.search_using_resume(
                user=user,
                sources=session.sources,
                location=None,
                max_keywords=5,
                per_source_limit=per_source_limit,
                search_query=None,
                include_resume_keywords=True,
            )
            session.total_jobs_found = result["total"]
            session.total_jobs_saved = len(result["items"])
            session.status = "completed"
            session.finished_at = datetime.utcnow()
            session.last_run_at = session.finished_at
            session.next_run_at, schedule = self._calculate_next_run(session.schedule, session.finished_at)
            session.schedule = schedule
            self.db.commit()
            return result
        except Exception as exc:
            logger.error(f"Automation session {session_id} failed: {exc}")
            session.status = "failed"
            session.error_message = str(exc)
            session.finished_at = datetime.utcnow()
            session.last_run_at = session.finished_at
            session.next_run_at, schedule = self._calculate_next_run(session.schedule, session.finished_at)
            session.schedule = schedule
            self.db.commit()
            raise

    def run_due_sessions(self, user: User, per_source_limit: int = 25) -> List[Tuple[int, str]]:
        """Run all sessions with next_run_at <= now."""
        now = datetime.utcnow()
        sessions = (
            self.db.query(JobSearchSession)
            .filter(JobSearchSession.automation_enabled.is_(True))
            .filter(JobSearchSession.next_run_at != None)  # noqa: E711
            .filter(JobSearchSession.next_run_at <= now)
            .all()
        )
        results: List[Tuple[int, str]] = []
        for session in sessions:
            try:
                self.run_session(user=user, session_id=session.id, per_source_limit=per_source_limit)
                results.append((session.id, "completed"))
            except Exception as exc:  # noqa: BLE001
                logger.error(f"Automation session {session.id} failed during scheduled run: {exc}")
                results.append((session.id, "failed"))
        return results

    def _normalize_schedule(self, schedule: Optional[dict]) -> dict:
        if schedule is None:
            schedule = {}
        schedule_type = schedule.get("type", "interval")
        if schedule_type != "interval":
            logger.warning("Unsupported schedule type '%s'; falling back to interval.", schedule_type)
            schedule_type = "interval"
        minutes = schedule.get("minutes", self.defaults.interval_minutes)
        if minutes <= 0:
            minutes = self.defaults.interval_minutes
        first_run = schedule.get("first_run_immediate", True)
        return {"type": schedule_type, "minutes": minutes, "first_run_immediate": first_run}

    def _calculate_next_run(self, schedule: Optional[dict], reference: datetime) -> Tuple[Optional[datetime], dict]:
        schedule = self._normalize_schedule(schedule)
        if not self.defaults.enabled:
            return None, schedule
        minutes = schedule.get("minutes", self.defaults.interval_minutes)
        if reference is None:
            reference = datetime.utcnow()
        if schedule.get("first_run_immediate", False):
            schedule["first_run_immediate"] = False
            return reference, schedule
        return reference + timedelta(minutes=minutes), schedule

