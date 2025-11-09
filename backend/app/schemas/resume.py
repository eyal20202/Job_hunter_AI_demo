"""
Resume schemas
"""
from pydantic import BaseModel
from typing import List, Optional, Dict, Any
from datetime import datetime


class ResumeResponse(BaseModel):
    """Resume response schema"""
    id: int
    user_id: int
    filename: str
    file_path: str
    file_type: str
    name: Optional[str]
    email: Optional[str]
    phone: Optional[str]
    skills: List[str]
    keywords: List[str]
    experience: List[Dict[str, Any]]
    education: List[Dict[str, Any]]
    languages: List[str]
    is_active: int
    version: int
    created_at: datetime
    updated_at: Optional[datetime]
    
    class Config:
        from_attributes = True


class ResumeCreate(BaseModel):
    """Resume create schema"""
    filename: str
    file_path: str
    file_type: str

