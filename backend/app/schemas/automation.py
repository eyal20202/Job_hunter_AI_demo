"""Schemas for job search automation and auto-apply operations."""
from __future__ import annotations

from datetime import datetime
from typing import List, Optional

from pydantic import BaseModel, Field


class AutomationSessionCreate(BaseModel):
    sources: Optional[List[str]] = Field(
        default=None,
        description="Job sources to include in the automated session",
    )
    keywords: Optional[List[str]] = Field(default=None, description="Optional keyword overrides")
    schedule: Optional[dict] = Field(
        default=None, description="Scheduling metadata (cron-like structure)"
    )
    automation_enabled: Optional[bool] = Field(
        default=None, description="Whether the session should auto-apply"
    )
    min_match_score: Optional[int] = Field(
        default=None, ge=0, le=100, description="Minimum score for inclusion"
    )


class AutomationSessionResponse(BaseModel):
    id: int
    user_id: Optional[int]
    status: str
    started_at: Optional[datetime]
    finished_at: Optional[datetime]
    last_run_at: Optional[datetime]
    next_run_at: Optional[datetime]
    total_jobs_found: int
    total_jobs_saved: int
    sources: List[str]
    keywords: List[str]
    error_message: Optional[str]
    schedule: dict
    automation_enabled: bool
    min_match_score: float
    max_applications_per_run: int

    class Config:
        from_attributes = True


class AutoApplyRequest(BaseModel):
    min_score: int = Field(ge=0, le=100, default=70)
    max_applications: int = Field(ge=1, default=10)
    confirm_each: bool = Field(default=True)


class AutoApplyResult(BaseModel):
    job_id: int
    success: bool
    message: str
    confirmation: Optional[str] = None
    provider: Optional[str] = None


class AutoApplyResponse(BaseModel):
    results: List[AutoApplyResult]
    total_requested: int

