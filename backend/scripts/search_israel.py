"""
Quick utility to run a targeted search against Israeli job boards.

Usage (inside backend container):
    python -m scripts.search_israel --email demo@example.com --query "Full Stack" \
        --sources alljobs,drushim,jobmaster --limit 10
"""
from __future__ import annotations

import argparse
from typing import List, Optional

from loguru import logger

from app.core.database import SessionLocal
from app.services.live_job_search import LiveJobSearchService
from app.models.user import User


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Run a live job search for Israeli sources.")
    parser.add_argument("--email", required=True, help="User email to use for resume/profile context.")
    parser.add_argument(
        "--query",
        default="Full Stack",
        help="Search query to run (default: %(default)s).",
    )
    parser.add_argument(
        "--location",
        default="Israel",
        help="Location filter to apply (default: %(default)s).",
    )
    parser.add_argument(
        "--sources",
        default="alljobs,drushim,jobmaster",
        help="Comma-separated list of sources to query.",
    )
    parser.add_argument(
        "--limit",
        type=int,
        default=10,
        help="Maximum number of jobs per source to fetch.",
    )
    return parser.parse_args()


def run_search(
    email: str,
    query: str,
    location: str,
    sources: List[str],
    per_source_limit: int,
) -> None:
    session = SessionLocal()
    try:
        user: Optional[User] = session.query(User).filter_by(email=email).first()
        if not user:
            logger.error("User %s not found. Please create the user/resume first.", email)
            return

        service = LiveJobSearchService(session)
        result = service.search_using_resume(
            user=user,
            sources=sources,
            location=location,
            per_source_limit=per_source_limit,
            search_query=query,
            include_resume_keywords=True,
        )

        items = result.get("items", [])
        metadata = result.get("metadata", {})
        print(
            f"Collected {result.get('total', len(items))} jobs "
            f"(sources={metadata.get('sources', sources)}, "
            f"keywords={metadata.get('keywords')})"
        )

        if not items:
            print("No jobs returned. Check credentials/cookies and try again.")
            return

        for job in items[: min(len(items), 10)]:
            score = getattr(job, "match_score", None)
            print(
                f"- [{job.source}] {job.title} @ {job.company} "
                f"({job.location}) score={score}"
            )
    finally:
        session.close()


def main() -> None:
    args = parse_args()
    sources = [src.strip() for src in args.sources.split(",") if src.strip()]
    run_search(
        email=args.email,
        query=args.query,
        location=args.location,
        sources=sources,
        per_source_limit=args.limit,
    )


if __name__ == "__main__":
    main()


