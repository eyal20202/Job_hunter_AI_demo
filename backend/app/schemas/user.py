"""
User schemas
"""
from pydantic import BaseModel, EmailStr
from typing import Optional
from datetime import datetime


class UserUpdate(BaseModel):
    """User update schema"""
    full_name: Optional[str] = None
    phone: Optional[str] = None
    preferred_location: Optional[str] = None
    preferred_job_type: Optional[str] = None
    match_threshold: Optional[int] = None


class UserResponse(BaseModel):
    """User response schema"""
    id: int
    email: str
    full_name: Optional[str]
    phone: Optional[str]
    is_active: bool
    preferred_location: Optional[str]
    preferred_job_type: Optional[str]
    match_threshold: int
    created_at: datetime
    
    class Config:
        from_attributes = True

