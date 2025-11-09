"""
Utility helpers for loading job search configuration (keywords, filters, automation settings).
"""
from __future__ import annotations

import os
from dataclasses import dataclass, field
from typing import Dict, List, Optional

import yaml
from loguru import logger

from app.core.config import settings


@dataclass
class KeywordRules:
    required: List[str] = field(default_factory=list)
    preferred: List[str] = field(default_factory=list)
    exclude: List[str] = field(default_factory=list)
    job_types: List[str] = field(default_factory=list)
    locations: List[str] = field(default_factory=list)


@dataclass
class SearchFilters:
    min_salary: Optional[int] = None
    experience_level: List[str] = field(default_factory=list)
    job_types: List[str] = field(default_factory=list)
    locations: List[str] = field(default_factory=list)
    posted_within_days: Optional[int] = None


@dataclass
class ApplicationSettings:
    cv_path: Optional[str] = None
    cover_letter_template: Optional[str] = None
    auto_apply: bool = False
    min_match_score: int = 70
    max_applications_per_day: int = 10
    max_applications_per_run: int = 10


@dataclass
class BrowserSettings:
    headless: bool = True
    user_agent: Optional[str] = None
    page_load_timeout: int = 30


@dataclass
class AutomationDefaults:
    enabled: bool = True
    interval_minutes: int = 360
    run_on_startup: bool = True


@dataclass
class JobSearchConfig:
    keyword_rules: KeywordRules = field(default_factory=KeywordRules)
    filters: SearchFilters = field(default_factory=SearchFilters)
    platforms: List[str] = field(default_factory=list)
    application: ApplicationSettings = field(default_factory=ApplicationSettings)
    browser: BrowserSettings = field(default_factory=BrowserSettings)
    automation: AutomationDefaults = field(default_factory=AutomationDefaults)
    credentials: Dict[str, Dict[str, str]] = field(default_factory=dict)


def _load_yaml_config(path: str) -> Dict:
    """Load YAML configuration if present."""
    if not os.path.exists(path):
        logger.warning(f"Job search configuration file not found at {path}")
        return {}
    with open(path, "r", encoding="utf-8") as handle:
        return yaml.safe_load(handle) or {}


def load_job_search_config() -> JobSearchConfig:
    """Load job search configuration (keywords, filters, platforms)."""
    raw_config = _load_yaml_config(settings.JOB_SEARCH_CONFIG_PATH)
    search_settings = raw_config.get("search_settings", {})
    keyword_settings = search_settings.get("keywords", {})
    filter_settings = search_settings.get("filters", {})
    application_settings = raw_config.get("application_settings", {})
    browser_settings = raw_config.get("browser_settings", {})
    automation_settings = raw_config.get("automation_settings", {})
    credentials = raw_config.get("credentials", {}) or {}

    keyword_rules = KeywordRules(
        required=[kw.strip() for kw in keyword_settings.get("required", []) if kw],
        preferred=[kw.strip() for kw in keyword_settings.get("preferred", []) if kw],
        exclude=[kw.strip() for kw in keyword_settings.get("exclude", []) if kw],
        job_types=[kw.strip() for kw in keyword_settings.get("job_types", []) if kw],
        locations=[kw.strip() for kw in keyword_settings.get("locations", []) if kw],
    )
    filters = SearchFilters(
        min_salary=filter_settings.get("min_salary"),
        experience_level=[lvl.strip() for lvl in filter_settings.get("experience_level", []) if lvl],
        job_types=[jt.strip() for jt in filter_settings.get("job_types", []) if jt],
        locations=[loc.strip() for loc in filter_settings.get("locations", []) if loc],
        posted_within_days=filter_settings.get("posted_within_days"),
    )
    application = ApplicationSettings(
        cv_path=application_settings.get("cv_path"),
        cover_letter_template=application_settings.get("cover_letter_template"),
        auto_apply=bool(application_settings.get("auto_apply", False)),
        min_match_score=int(application_settings.get("min_match_score", 70)),
        max_applications_per_day=int(application_settings.get("max_applications_per_day", 10)),
        max_applications_per_run=int(application_settings.get("max_applications_per_run", 10)),
    )
    browser = BrowserSettings(
        headless=bool(browser_settings.get("headless", True)),
        user_agent=browser_settings.get("user_agent"),
        page_load_timeout=int(browser_settings.get("page_load_timeout", 30)),
    )
    automation = AutomationDefaults(
        enabled=bool(automation_settings.get("enabled", True)),
        interval_minutes=int(automation_settings.get("interval_minutes", 360)),
        run_on_startup=bool(automation_settings.get("run_on_startup", True)),
    )

    platforms = search_settings.get("platforms", [])

    config = JobSearchConfig(
        keyword_rules=keyword_rules,
        filters=filters,
        platforms=platforms,
        application=application,
        browser=browser,
        automation=automation,
        credentials=credentials,
    )

    logger.info(
        "Loaded job search configuration",
        extra={
            "required_keywords": len(keyword_rules.required),
            "preferred_keywords": len(keyword_rules.preferred),
            "exclude_keywords": len(keyword_rules.exclude),
            "platforms": platforms,
        },
    )
    return config


# Cache configuration at import time; reload only on demand.
JOB_SEARCH_CONFIG = load_job_search_config()

