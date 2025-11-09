from datetime import datetime, timezone
from typing import List

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.api.v1.endpoints.auth import get_current_user
from app.core.database import get_db
from app.models.job import Job, JobApplication
from app.models.resume import Resume
from app.models.user import User
from app.schemas.application import ApplicationCreate, ApplicationResponse, ApplicationUpdate
from app.services.job_matching import JobMatchingService

router = APIRouter()


def _build_job_info(db: Session, job_id: int):
    from app.schemas.application import JobInfo

    job = db.query(Job).filter(Job.id == job_id).first()
    if not job:
        return None

    return JobInfo(
        id=job.id,
        title=job.title,
        company=job.company,
        location=job.location,
        source=job.source,
        source_url=job.source_url,
        application_url=job.application_url,
    )


def _build_application_response(application: JobApplication, db: Session) -> ApplicationResponse:
    job_info = _build_job_info(db, application.job_id) if application.job_id else None

    return ApplicationResponse(
        id=application.id,
        user_id=application.user_id,
        job_id=application.job_id,
        resume_id=application.resume_id,
        match_score=application.match_score,
        status=application.status,
        application_method=application.application_method,
        priority=application.priority,
        applied_at=application.applied_at,
        resume_submitted_at=application.resume_submitted_at,
        next_interview_at=application.next_interview_at,
        response_received_at=application.response_received_at,
        notes=application.notes,
        additional_details=application.additional_details,
        created_at=application.created_at,
        updated_at=application.updated_at,
        job=job_info,
    )


@router.post("/", response_model=ApplicationResponse, status_code=201)
def create_application(
    application_data: ApplicationCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Create a new job application"""
    # Verify job exists
    job = db.query(Job).filter(Job.id == application_data.job_id).first()
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
    
    # Check if application already exists
    existing = db.query(JobApplication).filter(
        JobApplication.user_id == current_user.id,
        JobApplication.job_id == application_data.job_id
    ).first()
    
    if existing:
        raise HTTPException(status_code=400, detail="Application already exists")
    
    # Get user's active resume
    resume = db.query(Resume).filter(
        Resume.user_id == current_user.id,
        Resume.is_active == 1
    ).first()
    
    # Calculate match score
    match_score = None
    if resume:
        matching_service = JobMatchingService()
        match_score = matching_service.calculate_match_score(resume, job)
    
    # Create application
    applied_at = application_data.applied_at
    if not applied_at and application_data.status and application_data.status != "saved":
        applied_at = datetime.now(timezone.utc)

    resume_submitted_at = application_data.resume_submitted_at or applied_at

    application = JobApplication(
        user_id=current_user.id,
        job_id=application_data.job_id,
        resume_id=resume.id if resume else None,
        match_score=match_score,
        status=application_data.status or "pending",
        application_method=application_data.application_method or "manual",
        priority=application_data.priority or "medium",
        applied_at=applied_at,
        resume_submitted_at=resume_submitted_at,
        next_interview_at=application_data.next_interview_at,
        notes=application_data.notes,
        additional_details=application_data.additional_details,
    )
    
    # Save application URL in notes if not already there
    if job.application_url and not application.notes:
        application.notes = f"Application URL: {job.application_url}"
    
    db.add(application)
    db.commit()
    db.refresh(application)
    
    return _build_application_response(application, db)


@router.get("/", response_model=List[ApplicationResponse])
def get_applications(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Get all applications for current user"""
    applications = db.query(JobApplication).filter(
        JobApplication.user_id == current_user.id
    ).order_by(JobApplication.created_at.desc()).all()
    
    return [_build_application_response(app, db) for app in applications]


@router.get("/{application_id}", response_model=ApplicationResponse)
def get_application(
    application_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Get a specific application"""
    application = db.query(JobApplication).filter(
        JobApplication.id == application_id,
        JobApplication.user_id == current_user.id
    ).first()
    
    if not application:
        raise HTTPException(status_code=404, detail="Application not found")
    
    return _build_application_response(application, db)


@router.put("/{application_id}", response_model=ApplicationResponse)
def update_application(
    application_id: int,
    application_update: ApplicationUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Update an application"""
    application = db.query(JobApplication).filter(
        JobApplication.id == application_id,
        JobApplication.user_id == current_user.id
    ).first()
    
    if not application:
        raise HTTPException(status_code=404, detail="Application not found")
    
    update_data = application_update.dict(exclude_unset=True)
    for field, value in update_data.items():
        setattr(application, field, value)
    
    db.commit()
    db.refresh(application)
    
    return _build_application_response(application, db)

