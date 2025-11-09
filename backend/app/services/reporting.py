"""
Reporting utilities for exporting job search results and activity.
"""
from __future__ import annotations

import csv
from datetime import datetime, timedelta
from pathlib import Path
from typing import Iterable, Optional

from loguru import logger
from sqlalchemy.orm import Session

from app.models.job import Job, JobApplication
from app.models.job_search_session import JobSearchSession


class ReportingService:
    def __init__(self, db: Session):
        self.db = db

    def export_jobs_to_csv(self, jobs: Iterable[Job], output_path: Path) -> Path:
        output_path.parent.mkdir(parents=True, exist_ok=True)
        with output_path.open("w", encoding="utf-8", newline="") as handle:
            writer = csv.writer(handle)
            writer.writerow(
                [
                    "Job ID",
                    "Title",
                    "Company",
                    "Location",
                    "Source",
                    "Score",
                    "Matched Required",
                    "Matched Preferred",
                    "Matched Locations",
                    "Posted Date",
                    "URL",
                ]
            )
            for job in jobs:
                writer.writerow(
                    [
                        job.id,
                        job.title,
                        job.company,
                        job.location,
                        job.source,
                        job.match_score,
                        ", ".join(job.matched_required or []),
                        ", ".join(job.matched_preferred or []),
                        ", ".join(job.matched_locations or []),
                        job.posted_date,
                        job.source_url,
                    ]
                )
        logger.info(f"Exported {output_path}")
        return output_path

    def daily_report(self, output_dir: Path) -> Path:
        today = datetime.utcnow().date()
        start = datetime.combine(today - timedelta(days=1), datetime.min.time())
        end = datetime.combine(today, datetime.min.time())

        jobs = (
            self.db.query(Job)
            .filter(Job.scraped_at >= start, Job.scraped_at < end)
            .order_by(Job.scraped_at.desc())
            .all()
        )

        filename = output_dir / f"daily_report_{today.isoformat()}.csv"
        return self.export_jobs_to_csv(jobs, filename)

    def weekly_stats(self) -> dict:
        seven_days_ago = datetime.utcnow() - timedelta(days=7)
        jobs = (
            self.db.query(Job)
            .filter(Job.scraped_at >= seven_days_ago)
            .count()
        )
        applications = (
            self.db.query(JobApplication)
            .filter(JobApplication.created_at >= seven_days_ago)
            .count()
        )
        histories = 0
        if hasattr(JobSearchSession, "last_run_at"):
            histories = (
                self.db.query(JobSearchSession)
                .filter(JobSearchSession.last_run_at.isnot(None))
                .filter(JobSearchSession.last_run_at >= seven_days_ago)
                .count()
            )
        return {
            "jobs_last_7_days": jobs,
            "applications_last_7_days": applications,
            "searches_last_7_days": histories,
        }

