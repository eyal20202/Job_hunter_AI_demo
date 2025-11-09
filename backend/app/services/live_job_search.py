"""
Live job search service that leverages resume keywords to query external providers.
"""
from __future__ import annotations

from datetime import datetime
from json import dumps as json_dumps
from typing import Any, AsyncGenerator, Dict, Iterable, List, Optional, Tuple

from dateutil import parser as date_parser

from loguru import logger
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.search_config import JOB_SEARCH_CONFIG
from app.models.job import Job
from app.models.job_search import JobSearchHistory
from app.models.resume import Resume
from app.models.user import User
from app.services.job_scraper import JobScraperService
from app.services.skill_extractor import SkillExtractor


class LiveJobSearchService:
    """Service responsible for running live job searches based on resume insights."""

    DEFAULT_SOURCES: Tuple[str, ...] = tuple(
        JOB_SEARCH_CONFIG.platforms
    ) or (
        "remotive",
        "arbeitnow",
        "remoteok",
        "themuse",
        "linkedin",
        "alljobs",
        "drushim",
        "jobmaster",
        "comeet",
        "indeed",
        "medulla",
        "startup_israel",
        "adzuna",
    )

    def __init__(self, db: Session):
        self.db = db
        self.scraper = JobScraperService()
        self.skill_extractor = SkillExtractor()

    def search_using_resume(
        self,
        user: User,
        sources: Optional[Iterable[str]] = None,
        location: Optional[str] = None,
        max_keywords: int = 5,
        per_source_limit: int = 25,
        search_query: Optional[str] = None,
        include_resume_keywords: bool = True,
    ) -> Dict[str, Any]:
        """
        Run a live job search using the user's active resume.

        Args:
            user: Authenticated user requesting the search.
            sources: External job providers to query.
            location: Optional location filter.
            max_keywords: How many resume keywords to include in the search phrase.
            per_source_limit: Maximum jobs to collect per provider.
            search_query: Optional manual search phrase supplied by the user.
            include_resume_keywords: Whether to enrich the query with resume keywords.

        Returns:
            Dictionary compatible with JobListResponse.
        """
        active_sources = self._normalise_sources(sources)
        if not active_sources:
            raise ValueError("No job sources provided for the live search.")

        resume = self._get_active_resume(user)
        if not resume:
            raise ValueError("No active resume found. Upload a resume first.")

        resume_keywords = self._collect_keywords(resume) if include_resume_keywords else []
        if include_resume_keywords and not resume_keywords:
            raise ValueError("Could not extract keywords from the resume. Update the resume and try again.")

        keyword_slice = resume_keywords[:max_keywords]
        combined_query = self._build_search_phrase(keyword_slice, search_query)
        if not combined_query:
            raise ValueError("A search query could not be constructed. Provide manual keywords or update the resume.")

        location = location or settings.DEFAULT_SEARCH_LOCATION

        logger.info(
            "Running live job search",
            extra={
                "user_id": user.id,
                "sources": active_sources,
                "query": combined_query,
                "keywords": keyword_slice,
                "location": location,
            },
        )

        aggregated_results: List[Dict[str, Any]] = []
        for source in active_sources:
            try:
                jobs = self.scraper.scrape(
                    source=source,
                    search_query=combined_query,
                    location=location,
                    max_results=per_source_limit,
                )
                if jobs:
                    filtered = [
                        job
                        for job in jobs[:per_source_limit]
                        if job.get("match_score", 0) >= JOB_SEARCH_CONFIG.application.min_match_score
                        and not job.get("excluded_terms")
                    ]
                    aggregated_results.extend(filtered)
            except Exception as exc:  # noqa: BLE001 - log and continue with other sources
                logger.error(f"Live job search failed for source '{source}': {exc}")

        if not aggregated_results:
            return {
                "items": [],
                "total": 0,
                "skip": 0,
                "limit": 0,
                "metadata": {
                    "keywords": keyword_slice,
                    "sources": active_sources,
                    "search_query": combined_query,
                    "jobs_collected": 0,
                    "search_history_id": None,
                },
            }

        saved_jobs = self._upsert_jobs(aggregated_results)
        search_history = JobSearchHistory(
            user_id=user.id,
            search_query=combined_query,
            location=location,
            source="resume-live",
            keywords=keyword_slice,
            sources=list(active_sources),
            jobs_found=len(aggregated_results),
            jobs_saved=len(saved_jobs),
            status="completed",
            completed_at=datetime.now(),
        )
        self.db.add(search_history)

        # Flush to assign IDs, then commit and refresh entities.
        self.db.flush()
        self.db.commit()

        for job in saved_jobs:
            self.db.refresh(job)
        self.db.refresh(search_history)

        return {
            "items": saved_jobs,
            "total": len(saved_jobs),
            "skip": 0,
            "limit": len(saved_jobs),
            "metadata": {
                "keywords": keyword_slice,
                "sources": list(active_sources),
                "search_query": combined_query,
                "jobs_collected": len(aggregated_results),
                "search_history_id": search_history.id,
            },
        }

    async def stream_search_using_resume(
        self,
        user: User,
        sources: Optional[Iterable[str]] = None,
        location: Optional[str] = None,
        max_keywords: int = 5,
        per_source_limit: int = 25,
        search_query: Optional[str] = None,
        include_resume_keywords: bool = True,
    ) -> AsyncGenerator[Dict[str, Any], None]:
        active_sources = self._normalise_sources(sources)
        if not active_sources:
            raise ValueError("No job sources provided for the live search.")

        resume = self._get_active_resume(user)
        if not resume:
            raise ValueError("No active resume found. Upload a resume first.")

        resume_keywords = self._collect_keywords(resume) if include_resume_keywords else []
        if include_resume_keywords and not resume_keywords:
            raise ValueError("Could not extract keywords from the resume. Update the resume and try again.")

        keyword_slice = resume_keywords[:max_keywords]
        combined_query = self._build_search_phrase(keyword_slice, search_query)
        if not combined_query:
            raise ValueError("A search query could not be constructed. Provide manual keywords or update the resume.")

        location = location or settings.DEFAULT_SEARCH_LOCATION

        logger.info(
            "Streaming live job search",
            extra={
                "user_id": user.id,
                "sources": active_sources,
                "query": combined_query,
                "keywords": keyword_slice,
                "location": location,
            },
        )

        search_history = JobSearchHistory(
            user_id=user.id,
            search_query=combined_query,
            location=location,
            source="resume-live-stream",
            keywords=keyword_slice,
            sources=list(active_sources),
            status="running",
        )
        self.db.add(search_history)
        self.db.flush()

        aggregate: List[Job] = []
        jobs_collected = 0

        try:
            for source in active_sources:
                status_payload = {
                    "type": "status",
                    "source": source,
                    "status": "started",
                    "search_history_id": search_history.id,
                }
                yield status_payload

                try:
                    jobs = self.scraper.scrape(
                        source=source,
                        search_query=combined_query,
                        location=location,
                        max_results=per_source_limit,
                    )
                    jobs = jobs[:per_source_limit]
                except Exception as exc:  # noqa: BLE001
                    logger.error(f"Streaming live search failed for '{source}': {exc}")
                    yield {
                        "type": "error",
                        "source": source,
                        "message": str(exc),
                        "search_history_id": search_history.id,
                    }
                    continue

                jobs_collected += len(jobs)

                if jobs:
                    saved_jobs = self._upsert_jobs(jobs)
                    aggregate.extend(saved_jobs)
                    self.db.flush()
                    for job in saved_jobs:
                        yield {
                            "type": "job",
                            "source": source,
                            "job": self._job_to_dict(job),
                            "search_history_id": search_history.id,
                        }

                yield {
                    "type": "status",
                    "source": source,
                    "status": "completed",
                    "jobs_found": len(jobs),
                    "search_history_id": search_history.id,
                }

        finally:
            search_history.jobs_found = jobs_collected
            search_history.jobs_saved = len(aggregate)
            search_history.status = "completed"
            search_history.completed_at = datetime.now()
            self.db.commit()
            yield {
                "type": "summary",
                "search_history_id": search_history.id,
                "keywords": keyword_slice,
                "sources": list(active_sources),
                "jobs_collected": jobs_collected,
                "jobs_saved": len(aggregate),
            }

    def _normalise_sources(self, sources: Optional[Iterable[str]]) -> Tuple[str, ...]:
        """Prepare the list of providers to query."""
        if not sources:
            return self.DEFAULT_SOURCES
        cleaned = tuple(sorted({src.strip().lower() for src in sources if src}))
        return cleaned or self.DEFAULT_SOURCES

    def _get_active_resume(self, user: User) -> Optional[Resume]:
        """Return the most recently updated active resume for the user."""
        return (
            self.db.query(Resume)
            .filter(Resume.user_id == user.id, Resume.is_active == 1)
            .order_by(Resume.updated_at.desc().nullslast())
            .first()
        )

    def _collect_keywords(self, resume: Resume) -> List[str]:
        """Collect keywords from the resume, falling back to NLP extraction."""
        keywords = []
        seen = set()

        for keyword in resume.keywords or []:
            cleaned = keyword.strip()
            if not cleaned:
                continue
            lowered = cleaned.lower()
            if lowered not in seen:
                seen.add(lowered)
                keywords.append(cleaned)

        if not keywords and resume.raw_text:
            extracted = self.skill_extractor.extract_skills_from_text(resume.raw_text)
            for skill in extracted:
                cleaned = skill.strip()
                if not cleaned:
                    continue
                lowered = cleaned.lower()
                if lowered not in seen:
                    seen.add(lowered)
                    keywords.append(cleaned)

        return keywords

    def _build_search_phrase(self, keywords: List[str], manual_query: Optional[str]) -> str:
        """Combine manual search input with resume keywords."""
        parts = []
        if manual_query:
            parts.append(manual_query.strip())
        if keywords:
            parts.append(" ".join(keywords))
        phrase = " ".join(part for part in parts if part).strip()
        return phrase

    def _upsert_jobs(self, jobs_data: List[Dict[str, Any]]) -> List[Job]:
        """Insert new jobs or update existing ones, returning ORM instances."""
        saved_jobs: List[Job] = []
        for job_data in jobs_data:
            source_url = job_data.get("source_url")
            if not source_url:
                continue

            # Normalize posted_date if provided as string
            posted_date = job_data.get("posted_date")
            if isinstance(posted_date, str):
                job_data["posted_date"] = self._parse_posted_date(posted_date)

            # Ensure required_experience defaults to dict
            if job_data.get("required_experience") is None:
                job_data["required_experience"] = {}

            existing = self.db.query(Job).filter(Job.source_url == source_url).first()
            if existing:
                for key, value in job_data.items():
                    if key in {"title", "company", "location", "description", "requirements", "job_type",
                               "salary_min", "salary_max", "salary_currency", "source", "application_url",
                               "application_email", "posted_date", "required_skills", "required_experience"}:
                        setattr(existing, key, value)
                saved_jobs.append(existing)
            else:
                job = Job(**job_data)
                self.db.add(job)
                saved_jobs.append(job)
        return saved_jobs

    def _job_to_dict(self, job: Job) -> Dict[str, Any]:
        return {
            "id": job.id,
            "title": job.title,
            "company": job.company,
            "location": job.location,
            "description": job.description,
            "requirements": job.requirements,
            "job_type": job.job_type,
            "salary_min": job.salary_min,
            "salary_max": job.salary_max,
            "salary_currency": job.salary_currency,
            "source": job.source,
            "source_url": job.source_url,
            "application_url": job.application_url,
            "application_email": job.application_email,
            "posted_date": job.posted_date.isoformat() if job.posted_date else None,
            "required_skills": job.required_skills or [],
            "review_status": job.review_status,
            "match_score": None,
        }

    @staticmethod
    def _parse_posted_date(value: Any) -> Optional[datetime]:
        """Parse posted date values coming from providers."""
        if isinstance(value, datetime):
            return value
        if not value:
            return None
        try:
            return date_parser.parse(value)
        except (ValueError, TypeError):
            return None

