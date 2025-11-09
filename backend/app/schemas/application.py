"""
Application schemas
"""
from pydantic import BaseModel
from typing import Optional
from datetime import datetime


class ApplicationCreate(BaseModel):
    """Application create schema"""
    job_id: int
    status: Optional[str] = "pending"
    application_method: Optional[str] = "manual"
    priority: Optional[str] = "medium"
    applied_at: Optional[datetime] = None
    resume_submitted_at: Optional[datetime] = None
    next_interview_at: Optional[datetime] = None
    notes: Optional[str] = None
    additional_details: Optional[str] = None


class ApplicationUpdate(BaseModel):
    """Application update schema"""
    status: Optional[str] = None
    notes: Optional[str] = None
    applied_at: Optional[datetime] = None
    resume_submitted_at: Optional[datetime] = None
    next_interview_at: Optional[datetime] = None
    priority: Optional[str] = None
    additional_details: Optional[str] = None
    response_received_at: Optional[datetime] = None


class JobInfo(BaseModel):
    """Job info for application response"""
    id: int
    title: str
    company: str
    location: Optional[str]
    source: str
    source_url: Optional[str]
    application_url: Optional[str] = None


class ApplicationResponse(BaseModel):
    """Application response schema"""
    id: int
    user_id: int
    job_id: int
    resume_id: Optional[int]
    match_score: Optional[float]
    status: str
    application_method: Optional[str]
    priority: Optional[str]
    applied_at: Optional[datetime]
    resume_submitted_at: Optional[datetime]
    next_interview_at: Optional[datetime]
    response_received_at: Optional[datetime]
    notes: Optional[str]
    additional_details: Optional[str]
    created_at: datetime
    updated_at: Optional[datetime]
    job: Optional[JobInfo] = None  # Job details
    
    class Config:
        from_attributes = True

