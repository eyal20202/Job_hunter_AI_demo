"""
Interactive utility to test individual scrapers and report diagnostics.

Run inside backend container:
    docker-compose exec backend python -m scripts.test_sites
"""
from __future__ import annotations

import argparse
import logging
from typing import Callable, Dict, List, Optional

from loguru import logger

from app.core.database import SessionLocal
from app.services.job_scraper import JobScraperService
from app.core.search_config import JOB_SEARCH_CONFIG


def configure_logging(verbose: bool) -> None:
    level = logging.DEBUG if verbose else logging.INFO
    logging.basicConfig(level=level)
    logger.remove()
    logger.add(lambda msg: print(msg, end=""), level=level)


def run_scraper(scraper_fn: Callable[..., List[Dict]], *args, **kwargs) -> None:
    """Invoke a scraper function and print summary."""
    jobs = scraper_fn(*args, **kwargs)
    if not jobs:
        logger.warning("No jobs returned.")
        return
    logger.info("Found %d jobs.", len(jobs))
    for job in jobs[:5]:
        logger.info("- [%s] %s @ %s (%s)", job.get("source"), job.get("title"), job.get("company"), job.get("location"))


def test_linkedin(service: JobScraperService, query: str) -> None:
    logger.info("Testing LinkedIn scraper with query '%s'", query)
    jobs = service.scrape_linkedin(query, location=JOB_SEARCH_CONFIG.keyword_rules.locations[0] if JOB_SEARCH_CONFIG.keyword_rules.locations else "Israel", max_results=5)
    if not jobs:
        logger.warning("LinkedIn returned no jobs.")
    for job in jobs:
        logger.info("- %s @ %s (%s) score=%s", job.get("title"), job.get("company"), job.get("location"), job.get("match_score"))


def test_alljobs(service: JobScraperService, query: str) -> None:
    logger.info("Testing AllJobs scraper with query '%s'", query)
    run_scraper(service.scrape_alljobs, query, max_results=5)


def test_drushim(service: JobScraperService, query: str) -> None:
    logger.info("Testing Drushim scraper with query '%s'", query)
    run_scraper(service.scrape_drushim, query, max_results=5)


def test_jobmaster(service: JobScraperService, query: str) -> None:
    logger.info("Testing JobMaster scraper with query '%s'", query)
    run_scraper(service.scrape_jobmaster, query, max_results=5)


def test_indeed(service: JobScraperService, query: str) -> None:
    logger.info("Testing Indeed scraper with query '%s'", query)
    run_scraper(service.scrape_indeed, query, location="Israel", max_results=5)


TESTS: Dict[str, Callable[[JobScraperService, str], None]] = {
    "linkedin": test_linkedin,
    "alljobs": test_alljobs,
    "drushim": test_drushim,
    "jobmaster": test_jobmaster,
    "indeed": test_indeed,
}


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Run targeted scraper diagnostics.")
    parser.add_argument("--query", default="Full Stack", help="Search query to use.")
    parser.add_argument(
        "--sites",
        default="linkedin,alljobs,drushim,jobmaster,indeed",
        help="Comma separated list of sites to test.",
    )
    parser.add_argument("--verbose", action="store_true", help="Enable verbose logging.")
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    configure_logging(args.verbose)
    sites = [site.strip().lower() for site in args.sites.split(",") if site.strip()]

    missing = [site for site in sites if site not in TESTS]
    if missing:
        logger.error("Unknown site(s): %s", ", ".join(missing))
        return

    service = JobScraperService()
    for site in sites:
        logger.info("=" * 60)
        TESTS[site](service, args.query)
    logger.info("=" * 60)
    logger.info("Diagnostics completed.")


if __name__ == "__main__":
    main()

