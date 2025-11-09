"""
Tests for job applications
"""
from datetime import datetime, timedelta

import pytest
from fastapi import status

from app.models.job import Job, JobApplication
from app.models.resume import Resume
from app.models.user import User


@pytest.fixture
def sample_job_with_url(db_session):
    """Create a sample job with application URL"""
    job = Job(
        title="Backend Developer",
        company="Tech Corp",
        location="Tel Aviv",
        description="Looking for backend developer",
        source="alljobs",
        source_url="https://example.com/job/1",
        application_url="https://example.com/apply/1",
        is_active=True
    )
    db_session.add(job)
    db_session.commit()
    db_session.refresh(job)
    return job


@pytest.fixture
def sample_resume(db_session, authenticated_client, test_user_data):
    """Create a sample resume"""
    # Get or create user
    from app.models.user import User
    user = db_session.query(User).filter(User.email == test_user_data["email"]).first()
    if not user:
        # User should already exist from authenticated_client fixture
        user_response = authenticated_client.get("/api/v1/auth/me")
        user_id = user_response.json()["id"]
        user = db_session.query(User).filter(User.id == user_id).first()
    
    resume = Resume(
        user_id=user.id,
        filename="test_resume.pdf",
        file_path="resumes/test/resume.pdf",
        file_type="pdf",
        is_active=1,
        skills=["Python", "JavaScript"],
        raw_text="Python JavaScript developer with 3 years of experience"
    )
    db_session.add(resume)
    db_session.commit()
    db_session.refresh(resume)
    return resume


def test_create_application(authenticated_client, sample_job_with_url, sample_resume):
    """Test creating a job application"""
    application_data = {
        "job_id": sample_job_with_url.id,
        "status": "pending",
        "application_method": "manual",
        "priority": "high",
    }
    
    response = authenticated_client.post("/api/v1/applications/", json=application_data)
    assert response.status_code == status.HTTP_201_CREATED
    data = response.json()
    assert data["job_id"] == sample_job_with_url.id
    assert data["status"] == "pending"
    assert data["application_method"] == "manual"
    assert data["priority"] == "high"
    assert "match_score" in data
    assert data["job"] is not None
    assert data["job"]["application_url"] == "https://example.com/apply/1"
    assert data["applied_at"] is not None
    assert data["resume_submitted_at"] is not None
    assert data["next_interview_at"] is None
    assert data["additional_details"] is None
    
    # Verify application URL was saved in notes
    assert "Application URL" in (data.get("notes") or "")


def test_create_application_duplicate(authenticated_client, sample_job_with_url):
    """Test creating duplicate application"""
    application_data = {
        "job_id": sample_job_with_url.id,
        "status": "pending",
        "application_method": "manual"
    }
    
    # Create first application
    response = authenticated_client.post("/api/v1/applications/", json=application_data)
    assert response.status_code == status.HTTP_201_CREATED
    
    # Try to create duplicate
    response = authenticated_client.post("/api/v1/applications/", json=application_data)
    assert response.status_code == status.HTTP_400_BAD_REQUEST
    assert "already exists" in response.json()["detail"].lower()


def test_create_application_job_not_found(authenticated_client):
    """Test creating application for non-existent job"""
    application_data = {
        "job_id": 99999,
        "status": "pending",
        "application_method": "manual"
    }
    
    response = authenticated_client.post("/api/v1/applications/", json=application_data)
    assert response.status_code == status.HTTP_404_NOT_FOUND


def test_get_applications(authenticated_client, sample_job_with_url):
    """Test getting all applications"""
    # Create application
    application_data = {
        "job_id": sample_job_with_url.id,
        "status": "pending",
        "application_method": "manual"
    }
    authenticated_client.post("/api/v1/applications/", json=application_data)
    
    # Get applications
    response = authenticated_client.get("/api/v1/applications/")
    assert response.status_code == status.HTTP_200_OK
    data = response.json()
    assert isinstance(data, list)
    assert len(data) >= 1
    assert data[0]["job"] is not None
    assert data[0]["job"]["title"] == "Backend Developer"
    assert data[0]["job"]["application_url"] == "https://example.com/apply/1"


def test_get_application_by_id(authenticated_client, sample_job_with_url):
    """Test getting a specific application"""
    # Create application
    application_data = {
        "job_id": sample_job_with_url.id,
        "status": "pending",
        "application_method": "manual"
    }
    create_response = authenticated_client.post("/api/v1/applications/", json=application_data)
    application_id = create_response.json()["id"]
    
    # Get application
    response = authenticated_client.get(f"/api/v1/applications/{application_id}")
    assert response.status_code == status.HTTP_200_OK
    data = response.json()
    assert data["id"] == application_id
    assert data["job"] is not None
    assert data["job"]["application_url"] == "https://example.com/apply/1"


def test_update_application(authenticated_client, sample_job_with_url):
    """Test updating an application"""
    # Create application
    application_data = {
        "job_id": sample_job_with_url.id,
        "status": "pending",
        "application_method": "manual"
    }
    create_response = authenticated_client.post("/api/v1/applications/", json=application_data)
    application_id = create_response.json()["id"]
    
    # Update application
    next_interview = (datetime.utcnow() + timedelta(days=3)).isoformat()
    resume_sent = datetime.utcnow().isoformat()
    update_data = {
        "status": "submitted",
        "notes": "Applied via company website",
        "priority": "medium",
        "additional_details": "Recruiter: Dana",
        "next_interview_at": next_interview,
        "resume_submitted_at": resume_sent,
    }
    response = authenticated_client.put(f"/api/v1/applications/{application_id}", json=update_data)
    assert response.status_code == status.HTTP_200_OK
    data = response.json()
    assert data["status"] == "submitted"
    assert data["notes"] == "Applied via company website"
    assert data["priority"] == "medium"
    assert data["additional_details"] == "Recruiter: Dana"
    assert data["next_interview_at"].startswith(next_interview[:16])
    assert data["resume_submitted_at"].startswith(resume_sent[:16])


def test_update_application_not_found(authenticated_client):
    """Test updating non-existent application"""
    update_data = {
        "status": "submitted"
    }
    response = authenticated_client.put("/api/v1/applications/99999", json=update_data)
    assert response.status_code == status.HTTP_404_NOT_FOUND


def test_application_match_score(authenticated_client, sample_job_with_url, sample_resume):
    """Test that application includes match score"""
    application_data = {
        "job_id": sample_job_with_url.id,
        "status": "pending",
        "application_method": "manual"
    }
    
    response = authenticated_client.post("/api/v1/applications/", json=application_data)
    assert response.status_code == status.HTTP_201_CREATED
    data = response.json()
    assert "match_score" in data
    assert data["match_score"] is not None
    assert 0 <= data["match_score"] <= 100


def test_application_with_job_details(authenticated_client, db_session):
    """Test application includes full job details"""
    job = Job(
        title="Full Stack Developer",
        company="StartupXYZ",
        location="Haifa",
        description="Full stack developer needed",
        source="jobmaster",
        source_url="https://example.com/job/2",
        application_url="https://example.com/apply/2",
        is_active=True
    )
    db_session.add(job)
    db_session.commit()
    db_session.refresh(job)
    
    application_data = {
        "job_id": job.id,
        "status": "pending",
        "application_method": "manual"
    }
    
    response = authenticated_client.post("/api/v1/applications/", json=application_data)
    assert response.status_code == status.HTTP_201_CREATED
    data = response.json()
    assert data["job"]["id"] == job.id
    assert data["job"]["title"] == "Full Stack Developer"
    assert data["job"]["company"] == "StartupXYZ"
    assert data["job"]["location"] == "Haifa"
    assert data["job"]["source"] == "jobmaster"
    assert data["job"]["source_url"] == "https://example.com/job/2"
    assert data["job"]["application_url"] == "https://example.com/apply/2"

