"""Shared dataclasses for application automation."""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, Optional


@dataclass
class ApplicationResult:
    """Outcome of attempting to submit an application automatically."""

    job_id: int
    success: bool
    message: str
    confirmation: Optional[str] = None
    provider: Optional[str] = None


@dataclass
class ApplicationAssets:
    """Context and resources required by auto-apply providers."""

    cv_path: Optional[str] = None
    cover_letter_template: Optional[str] = None
    user_agent: Optional[str] = None
    headless: bool = True
    page_load_timeout: int = 30
    credentials: Dict[str, Dict[str, str]] = field(default_factory=dict)
    user_profile: Dict[str, Optional[str]] = field(default_factory=dict)

