"""
Job search history schemas
"""
from pydantic import BaseModel
from datetime import datetime
from typing import Optional, List


class JobSearchHistoryResponse(BaseModel):
    """Job search history response"""
    id: int
    user_id: int
    search_query: str
    location: Optional[str]
    source: str
    keywords: Optional[List[str]]
    sources: Optional[List[str]]
    jobs_found: int
    jobs_saved: int
    task_id: Optional[str]
    status: str
    error_message: Optional[str]
    created_at: datetime
    completed_at: Optional[datetime]
    
    class Config:
        from_attributes = True

