"""
Job management endpoints
"""
from datetime import datetime
from typing import AsyncGenerator, Dict, List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import desc, func
from sqlalchemy.orm import Session
from sqlalchemy.sql import nullslast

from app.core.database import get_db
from app.models.user import User
from app.models.job import Job
from app.models.resume import Resume
from app.models.job_search_session import JobSearchSession
from app.api.v1.endpoints.auth import get_current_user
from app.schemas.job import (
    JobResponse,
    JobListResponse,
    JobScrapeRequest,
    JobScrapeResponse,
    JobReviewRequest,
    JobReviewStatsResponse,
    ResumeJobSearchRequest,
)
from app.schemas.job_search import JobSearchHistoryResponse
from app.schemas.automation import (
    AutomationSessionCreate,
    AutomationSessionResponse,
    AutoApplyRequest,
    AutoApplyResponse,
    AutoApplyResult,
)
from app.services.job_matching import JobMatchingService
from app.services.live_job_search import LiveJobSearchService
from app.services.automation import AutomationService
from app.services.application_manager import ApplicationManager
from app.tasks.job_scraping import scrape_jobs_task, scrape_all_sources_task
from app.models.job_search import JobSearchHistory
from loguru import logger
from fastapi.responses import StreamingResponse
import asyncio

router = APIRouter()


@router.get("/", response_model=JobListResponse)
def get_jobs(
    skip: int = Query(0, ge=0),
    limit: int = Query(20, ge=1, le=100),
    location: Optional[str] = None,
    job_type: Optional[str] = None,
    company: Optional[str] = None,
    source: Optional[str] = None,
    search: Optional[str] = None,
    review_status: Optional[str] = None,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Get list of jobs with optional filters"""
    query = db.query(Job).filter(Job.is_active == True)
    
    if location:
        query = query.filter(Job.location.ilike(f"%{location}%"))
    if job_type:
        query = query.filter(Job.job_type == job_type)
    if company:
        query = query.filter(Job.company.ilike(f"%{company}%"))
    if source:
        query = query.filter(Job.source == source)
    if review_status:
        query = query.filter(Job.review_status == review_status)
    if search:
        # Search in title, company, description, required_skills
        # Case-insensitive search
        search_filter = f"%{search.lower()}%"
        query = query.filter(
            (Job.title.ilike(search_filter)) |
            (Job.company.ilike(search_filter)) |
            (Job.description.ilike(search_filter)) |
            (Job.source.ilike(search_filter))
        )
        # Also search in required_skills (JSON array)
        # Note: PostgreSQL JSON search requires specific syntax
        # For now, we'll search in the text fields
    
    total = query.count()
    # Order by posted_date desc, or by id desc if posted_date is null
    jobs = query.order_by(nullslast(desc(Job.posted_date)), desc(Job.id)).offset(skip).limit(limit).all()
    
    return {
        "items": jobs,
        "total": total,
        "skip": skip,
        "limit": limit
    }


@router.get("/matched", response_model=JobListResponse)
def get_matched_jobs(
    skip: int = Query(0, ge=0),
    limit: int = Query(20, ge=1, le=100),
    min_score: int = Query(70, ge=0, le=100),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Get jobs matched to current user's resume"""
    # Get user's active resume
    resume = db.query(Resume).filter(
        Resume.user_id == current_user.id,
        Resume.is_active == 1
    ).first()
    
    if not resume:
        raise HTTPException(status_code=404, detail="No active resume found. Please upload a resume first.")
    
    # Get all active jobs
    jobs = db.query(Job).filter(Job.is_active == True).all()
    
    # Match jobs
    matching_service = JobMatchingService()
    matched_jobs_with_scores = []
    
    for job in jobs:
        score = matching_service.calculate_match_score(resume, job)
        if score >= min_score:
            # Create a dict with job data and match score
            job_dict = {
                "id": job.id,
                "title": job.title,
                "company": job.company,
                "location": job.location,
                "description": job.description,
                "requirements": job.requirements,
                "job_type": job.job_type,
                "salary_min": job.salary_min,
                "salary_max": job.salary_max,
                "salary_currency": job.salary_currency,
                "source": job.source,
                "source_url": job.source_url,
                "application_url": job.application_url,
                "application_email": job.application_email,
                "posted_date": job.posted_date,
                "required_skills": job.required_skills,
                "match_score": score,
                "review_status": job.review_status,
                "reviewed_at": job.reviewed_at,
                "reviewed_by_id": job.reviewed_by_id,
            }
            matched_jobs_with_scores.append(job_dict)
    
    # Sort by match score
    matched_jobs_with_scores.sort(key=lambda x: x["match_score"], reverse=True)
    
    total = len(matched_jobs_with_scores)
    paginated_jobs = matched_jobs_with_scores[skip:skip + limit]
    
    return {
        "items": paginated_jobs,
        "total": total,
        "skip": skip,
        "limit": limit
    }


@router.get("/search-history", response_model=List[JobSearchHistoryResponse])
def get_search_history(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
    skip: int = Query(0, ge=0),
    limit: int = Query(20, ge=1, le=100)
):
    """Get job search history for current user"""
    searches = db.query(JobSearchHistory).filter(
        JobSearchHistory.user_id == current_user.id
    ).order_by(JobSearchHistory.created_at.desc()).offset(skip).limit(limit).all()
    return searches


@router.post("/resume-search", response_model=JobListResponse)
def search_jobs_with_resume(
    search_request: ResumeJobSearchRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Run a live job search using the user's resume keywords."""
    try:
        live_search_service = LiveJobSearchService(db)
        result = live_search_service.search_using_resume(
            user=current_user,
            sources=search_request.sources,
            location=search_request.location,
            max_keywords=search_request.max_keywords,
            per_source_limit=search_request.per_source_limit,
            search_query=search_request.search_query,
            include_resume_keywords=search_request.include_resume_keywords,
        )
        return result
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except Exception as exc:  # noqa: BLE001
        logger.exception(f"Error during resume-based job search: {exc}")
        raise HTTPException(status_code=500, detail="Failed to run resume-based job search.") from exc


@router.post("/resume-search/stream")
async def stream_jobs_with_resume(
    search_request: ResumeJobSearchRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Stream live job search results as newline-delimited JSON."""

    service = LiveJobSearchService(db)

    async def event_generator() -> AsyncGenerator[str, None]:
        try:
            async for event in service.stream_search_using_resume(
                user=current_user,
                sources=search_request.sources,
                location=search_request.location,
                max_keywords=search_request.max_keywords,
                per_source_limit=search_request.per_source_limit,
                search_query=search_request.search_query,
                include_resume_keywords=search_request.include_resume_keywords,
            ):
                yield service.json_dumps(event) + "\n"
                await asyncio.sleep(0)
        except ValueError as exc:
            yield service.json_dumps({"type": "error", "detail": str(exc)}) + "\n"
        except Exception as exc:  # noqa: BLE001
            logger.exception(f"Error during streaming live search: {exc}")
            yield service.json_dumps({"type": "error", "detail": "Failed to run resume-based job search."}) + "\n"

    return StreamingResponse(event_generator(), media_type="application/x-ndjson")


@router.post("/scrape", response_model=JobScrapeResponse)
def trigger_job_scraping(
    scrape_request: JobScrapeRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Trigger job scraping from specified sources"""
    try:
        source = scrape_request.source
        search_query = scrape_request.search_query
        location = scrape_request.location or "Israel"

        # Create search history record
        all_sources = [
            "alljobs",
            "jobmaster",
            "remotive",
            "arbeitnow",
            "remoteok",
            "themuse",
            "linkedin",
            "medulla",
            "startup_israel",
        ]
        search_history = JobSearchHistory(
            user_id=current_user.id,
            search_query=search_query,
            location=location,
            source=source,
            keywords=None,
            sources=[source] if source != "all" else all_sources,
            status="pending"
        )
        db.add(search_history)
        db.commit()
        db.refresh(search_history)

        if source == "all":
            task = scrape_all_sources_task.delay(search_query, location)
            # For "all" sources, we don't have a single search_history_id
            # The task will handle multiple sources separately
        else:
            # Pass search_history_id to the task
            task = scrape_jobs_task.delay(source, search_query, location, search_history.id)
        
        # Update search history with task ID
        search_history.task_id = task.id
        search_history.status = "running"
        db.commit()
        
        return {
            "status": "initiated",
            "task_id": task.id,
            "search_id": search_history.id,
            "message": f"Job scraping initiated for {source if source != 'all' else 'all sources'} with query: {search_query}"
        }
    
    except Exception as e:
        logger.error(f"Error triggering job scraping: {e}")
        raise HTTPException(status_code=500, detail=f"Error triggering job scraping: {str(e)}")


@router.get("/review-stats", response_model=JobReviewStatsResponse)
def get_job_review_stats(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Return aggregated counts of jobs per review status."""
    counts = (
        db.query(Job.review_status, func.count(Job.id))
        .filter(Job.is_active == True)
        .group_by(Job.review_status)
        .all()
    )

    stats = {status: count for status, count in counts}
    pending = stats.get("pending", 0)
    approved = stats.get("approved", 0)
    skipped = stats.get("skipped", 0)
    total = pending + approved + skipped

    return JobReviewStatsResponse(
        pending=pending,
        approved=approved,
        skipped=skipped,
        total=total,
    )


@router.get("/{job_id}", response_model=JobResponse)
def get_job(
    job_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Get a specific job"""
    job = db.query(Job).filter(Job.id == job_id).first()

    if not job:
        raise HTTPException(status_code=404, detail="Job not found")

    return job


@router.post("/{job_id}/review", response_model=JobResponse)
def review_job(
    job_id: int,
    review_request: JobReviewRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Approve, skip, or reset a job review status."""
    job = db.query(Job).filter(Job.id == job_id).first()
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")

    action = review_request.action
    if action == "approve":
        job.review_status = "approved"
        job.reviewed_at = datetime.utcnow()
        job.reviewed_by_id = current_user.id
    elif action == "skip":
        job.review_status = "skipped"
        job.reviewed_at = datetime.utcnow()
        job.reviewed_by_id = current_user.id
    elif action == "reset":
        job.review_status = "pending"
        job.reviewed_at = None
        job.reviewed_by_id = None
    else:
        raise HTTPException(status_code=400, detail="Unsupported review action")

    db.commit()
    db.refresh(job)
    return job


@router.get("/automation/sessions", response_model=List[AutomationSessionResponse])
def list_automation_sessions(
    skip: int = Query(0, ge=0),
    limit: int = Query(20, ge=1, le=100),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    query = (
        db.query(JobSearchSession)
        .filter((JobSearchSession.user_id == current_user.id) | (JobSearchSession.user_id.is_(None)))
        .order_by(JobSearchSession.started_at.desc().nullslast())
    )
    total = query.count()
    sessions = query.offset(skip).limit(limit).all()
    return sessions


@router.post("/automation/sessions", response_model=AutomationSessionResponse)
def create_automation_session(
    payload: AutomationSessionCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    service = AutomationService(db)
    session = service.create_session(
        user=current_user,
        sources=payload.sources,
        keywords=payload.keywords,
        schedule=payload.schedule,
        min_match_score=payload.min_match_score,
        automation_enabled=payload.automation_enabled,
    )
    return session


@router.post("/automation/sessions/{session_id}/run", response_model=JobListResponse)
def run_automation_session(
    session_id: int,
    per_source_limit: int = Query(25, ge=1, le=100),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    service = AutomationService(db)
    try:
        result = service.run_session(user=current_user, session_id=session_id, per_source_limit=per_source_limit)
        return result
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except Exception as exc:  # noqa: BLE001
        logger.exception(f"Automation session run failed: {exc}")
        raise HTTPException(status_code=500, detail="Failed to run automation session") from exc


@router.post("/automation/auto-apply", response_model=AutoApplyResponse)
def auto_apply_jobs_endpoint(
    request: AutoApplyRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    manager = ApplicationManager(db)
    jobs = (
        db.query(Job)
        .filter(Job.match_score != None, Job.match_score >= request.min_score)
        .order_by(nullslast(desc(Job.posted_date)), desc(Job.id))
        .limit(request.max_applications)
        .all()
    )

    results = manager.auto_apply_jobs(
        user=current_user,
        jobs=jobs,
        confirm_each=request.confirm_each,
    )

    mapped_results = [
        AutoApplyResult(
            job_id=result.job_id,
            success=result.success,
            message=result.message,
            confirmation=result.confirmation,
            provider=result.provider,
        )
        for result in results
    ]

    return AutoApplyResponse(results=mapped_results, total_requested=len(jobs))

