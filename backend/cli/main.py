"""
Command-line interface for the Job Hunter backend.

Usage examples:
    python -m backend.cli.main search --email user@example.com --query "Python developer"
    python -m backend.cli.main apply --email user@example.com --min-score 80 --max 5 --confirm-each false
"""
from __future__ import annotations

from pathlib import Path
from typing import List, Optional

import typer
from loguru import logger

from app.core.database import SessionLocal
from app.core.search_config import JOB_SEARCH_CONFIG
from app.models.user import User
from app.services import (
    ApplicationManager,
    AutomationService,
    LiveJobSearchService,
)
from app.services.reporting import ReportingService

cli = typer.Typer(add_completion=False)


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def get_user(db, email: str) -> User:
    user = db.query(User).filter(User.email == email).first()
    if not user:
        raise typer.BadParameter(f"User with email {email} not found")
    return user


@cli.command()
def search(
    email: str = typer.Argument(
        ..., help="User email (used to resolve resume and preferences)"
    ),
    query: Optional[str] = typer.Option(None, "--query", "-q", help="Manual search phrase"),
    sources: Optional[str] = typer.Option(
        None, "--sources", help="Comma-separated list of providers"
    ),
    location: Optional[str] = typer.Option(None, "--location", "-l", help="Override location"),
    max_keywords: int = typer.Option(5, "--max-keywords", help="Number of keywords to derive from resume"),
    per_source_limit: int = typer.Option(25, "--limit", help="Max jobs per provider"),
    skip_resume_keywords: bool = typer.Option(
        False, "--no-resume-keywords", help="Disable resume-derived keywords", is_flag=True
    ),
):
    """Run a live job search and show summaries."""
    db = next(get_db())
    user = get_user(db, email)
    service = LiveJobSearchService(db)

    source_list = None
    if sources:
        source_list = [src.strip() for src in sources.split(",") if src.strip()]

    include_resume_keywords = not skip_resume_keywords

    result = service.search_using_resume(
        user=user,
        sources=source_list,
        location=location,
        max_keywords=max_keywords,
        per_source_limit=per_source_limit,
        search_query=query,
        include_resume_keywords=include_resume_keywords,
    )

    typer.echo(f"Collected {result['total']} jobs (keywords={result['metadata']['keywords']})")
    for job in result["items"][:10]:
        typer.echo(
            f"- [{job.source}] {job.title} @ {job.company} "
            f"(score={getattr(job, 'match_score', None)}) -> {job.source_url}"
        )


@cli.command()
def apply(
    email: str = typer.Option(..., help="User email to apply as"),
    min_score: int = typer.Option(
        JOB_SEARCH_CONFIG.application.min_match_score,
        "--min-score",
        help="Skip jobs below this score",
    ),
    max_applications: int = typer.Option(
        JOB_SEARCH_CONFIG.application.max_applications_per_day,
        "--max",
        help="Maximum applications to queue in this run",
    ),
    confirm_each: bool = typer.Option(
        True,
        "--confirm-each",
        help="Preview instead of submitting (set to false to auto-submit)",
        show_default=True,
    ),
):
    """
    Auto-apply to recent jobs that meet the score threshold.
    """
    from app.models.job import Job  # lazy import to avoid circular

    db = next(get_db())
    user = get_user(db, email)
    manager = ApplicationManager(db)

    jobs = (
        db.query(Job)
        .filter(Job.match_score >= min_score)
        .order_by(Job.posted_date.desc())
        .limit(max_applications)
        .all()
    )

    results = manager.auto_apply_jobs(
        user=user,
        jobs=jobs,
        confirm_each=confirm_each,
    )

    for res in results:
        typer.echo(f"[{res.job_id}] {res.message}")


@cli.command()
def stats():
    """Display weekly statistics."""
    db = next(get_db())
    service = ReportingService(db)
    data = service.weekly_stats()
    typer.echo("Weekly statistics:")
    for key, value in data.items():
        typer.echo(f"- {key}: {value}")


@cli.command()
def export(
    output: Path = typer.Option(
        Path("./reports/jobs.csv"), "--output", "-o", help="Destination CSV path"
    ),
    days: int = typer.Option(7, "--days", help="Export jobs from the last N days"),
):
    """Export scraped jobs to CSV."""
    from datetime import datetime, timedelta
    from app.models.job import Job  # lazy import

    db = next(get_db())
    cutoff = datetime.utcnow() - timedelta(days=days)
    jobs = (
        db.query(Job)
        .filter(Job.scraped_at >= cutoff)
        .order_by(Job.scraped_at.desc())
        .all()
    )

    service = ReportingService(db)
    service.export_jobs_to_csv(jobs, output)
    typer.echo(f"CSV exported to {output}")


def main():
    try:
        cli()
    except Exception as exc:  # noqa: BLE001
        logger.error(f"CLI error: {exc}")
        raise


if __name__ == "__main__":
    main()

