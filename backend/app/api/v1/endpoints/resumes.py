"""
Resume management endpoints
"""
from typing import List
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.models.user import User
from app.models.resume import Resume
from app.api.v1.endpoints.auth import get_current_user
from app.schemas.resume import ResumeResponse, ResumeCreate
from app.services.resume_parser import ResumeParserService
from app.services.storage import StorageService
from loguru import logger

router = APIRouter()


@router.post("/upload", response_model=ResumeResponse, status_code=201)
async def upload_resume(
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Upload and parse a resume"""
    # Validate file type
    if file.content_type not in ["application/pdf", "application/vnd.openxmlformats-officedocument.wordprocessingml.document"]:
        raise HTTPException(status_code=400, detail="Only PDF and DOCX files are allowed")
    
    try:
        # Read file content once
        file_content = await file.read()
        
        # Reset file pointer for storage upload
        await file.seek(0)
        
        # Upload to storage
        storage_service = StorageService()
        file_path = await storage_service.upload_file(file, f"resumes/{current_user.id}/")
        
        # Reset file pointer again for parsing
        await file.seek(0)
        
        # Parse resume
        parser_service = ResumeParserService()
        parsed_data = await parser_service.parse_resume(file, file_path)
        
        # Normalize file type
        file_type = "pdf" if file.content_type == "application/pdf" else "docx"
        
        # Save to database
        resume = Resume(
            user_id=current_user.id,
            filename=file.filename,
            file_path=file_path,
            file_type=file_type,
            **parsed_data
        )
        
        db.add(resume)
        db.commit()
        db.refresh(resume)
        
        return resume
    
    except Exception as e:
        import traceback
        logger.error(f"Error processing resume: {str(e)}\n{traceback.format_exc()}")
        raise HTTPException(status_code=500, detail=f"Error processing resume: {str(e)}")


@router.get("/", response_model=List[ResumeResponse])
def get_resumes(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Get all resumes for current user"""
    resumes = db.query(Resume).filter(Resume.user_id == current_user.id).all()
    return resumes


@router.get("/{resume_id}", response_model=ResumeResponse)
def get_resume(
    resume_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Get a specific resume"""
    resume = db.query(Resume).filter(
        Resume.id == resume_id,
        Resume.user_id == current_user.id
    ).first()
    
    if not resume:
        raise HTTPException(status_code=404, detail="Resume not found")
    
    return resume


@router.delete("/{resume_id}", status_code=204)
def delete_resume(
    resume_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Delete a resume"""
    resume = db.query(Resume).filter(
        Resume.id == resume_id,
        Resume.user_id == current_user.id
    ).first()
    
    if not resume:
        raise HTTPException(status_code=404, detail="Resume not found")
    
    # Delete from storage
    storage_service = StorageService()
    storage_service.delete_file(resume.file_path)
    
    # Delete from database
    db.delete(resume)
    db.commit()
    
    return None

