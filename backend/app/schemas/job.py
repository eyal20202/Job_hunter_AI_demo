"""
Job schemas
"""
from pydantic import BaseModel, Field
from typing import List, Optional, Dict, Any, Literal
from datetime import datetime


class JobResponse(BaseModel):
    """Job response schema"""
    id: int
    title: str
    company: str
    location: Optional[str]
    description: Optional[str]
    requirements: Optional[str]
    job_type: Optional[str]
    salary_min: Optional[float]
    salary_max: Optional[float]
    salary_currency: str
    source: str
    source_url: str
    application_url: Optional[str]
    application_email: Optional[str]
    posted_date: Optional[datetime]
    required_skills: List[str]
    match_score: Optional[float] = None  # Added for matched jobs
    matched_required: Optional[List[str]] = None
    matched_preferred: Optional[List[str]] = None
    matched_job_types: Optional[List[str]] = None
    matched_locations: Optional[List[str]] = None
    excluded_terms: Optional[List[str]] = None
    review_status: str = "pending"
    reviewed_at: Optional[datetime] = None
    reviewed_by_id: Optional[int] = None

    class Config:
        from_attributes = True


class JobListResponse(BaseModel):
    """Job list response schema"""
    items: List[JobResponse]
    total: int
    skip: int
    limit: int
    metadata: Optional[Dict[str, Any]] = None


class JobScrapeRequest(BaseModel):
    """Job scraping request schema"""
    source: str  # alljobs, jobmaster, linkedin, glassdoor, or "all"
    search_query: str
    location: Optional[str] = "Israel"


class ResumeJobSearchRequest(BaseModel):
    """Request payload for resume-driven job search"""
    sources: Optional[List[str]] = Field(
        default_factory=lambda: [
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
        ],
        description="External providers to query for jobs"
    )
    location: Optional[str] = Field(
        default=None,
        description="Optional location filter applied to the providers that support it"
    )
    max_keywords: int = Field(
        default=5,
        ge=1,
        le=15,
        description="Maximum number of keywords derived from the resume to use in the search query"
    )
    per_source_limit: int = Field(
        default=25,
        ge=1,
        le=100,
        description="Maximum number of jobs to collect per provider"
    )
    search_query: Optional[str] = Field(
        default=None,
        description="Optional custom search phrase to combine with resume keywords"
    )
    include_resume_keywords: bool = Field(
        default=True,
        description="Whether to include keywords derived from the resume when building the search query"
    )


class JobScrapeResponse(BaseModel):
    """Job scraping response schema"""
    status: str
    task_id: Optional[str] = None
    search_id: Optional[int] = None
    message: str


class JobReviewRequest(BaseModel):
    """Request payload for reviewing a job"""
    action: Literal["approve", "skip", "reset"]


class JobReviewStatsResponse(BaseModel):
    """Summary of job review statuses"""
    pending: int
    approved: int
    skipped: int
    total: int

