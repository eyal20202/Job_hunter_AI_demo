"""
Tests for job endpoints
"""
import pytest
from fastapi import status
from datetime import datetime
from app.models.job import Job


@pytest.fixture
def sample_job_data():
    """Sample job data for testing"""
    return {
        "title": "Software Engineer",
        "company": "Test Company",
        "location": "Tel Aviv",
        "description": "We are looking for a software engineer",
        "requirements": "Python, JavaScript, 3+ years experience",
        "job_type": "full-time",
        "source": "test",
        "source_url": "https://example.com/job/1",
        "is_active": True,
        "required_skills": ["Python", "JavaScript"],
        "required_experience": {"level": "mid", "min_years": 3}
    }


def test_get_jobs_empty(authenticated_client):
    """Test getting jobs when database is empty"""
    response = authenticated_client.get("/api/v1/jobs/")
    assert response.status_code == status.HTTP_200_OK
    data = response.json()
    assert data["total"] == 0
    assert len(data["items"]) == 0


def test_get_jobs_with_filters(authenticated_client, db_session, sample_job_data):
    """Test getting jobs with filters"""
    # Create test job
    job = Job(**sample_job_data)
    db_session.add(job)
    db_session.commit()
    
    # Test location filter
    response = authenticated_client.get("/api/v1/jobs/?location=Tel Aviv")
    assert response.status_code == status.HTTP_200_OK
    data = response.json()
    assert data["total"] >= 1
    
    # Test company filter
    response = authenticated_client.get("/api/v1/jobs/?company=Test Company")
    assert response.status_code == status.HTTP_200_OK
    data = response.json()
    assert data["total"] >= 1


def test_get_job_by_id(authenticated_client, db_session, sample_job_data):
    """Test getting a specific job"""
    job = Job(**sample_job_data)
    db_session.add(job)
    db_session.commit()
    db_session.refresh(job)
    
    response = authenticated_client.get(f"/api/v1/jobs/{job.id}")
    assert response.status_code == status.HTTP_200_OK
    data = response.json()
    assert data["title"] == sample_job_data["title"]
    assert data["company"] == sample_job_data["company"]


def test_get_job_not_found(authenticated_client):
    """Test getting a non-existent job"""
    response = authenticated_client.get("/api/v1/jobs/99999")
    assert response.status_code == status.HTTP_404_NOT_FOUND


def test_get_matched_jobs_no_resume(authenticated_client):
    """Test getting matched jobs without resume"""
    response = authenticated_client.get("/api/v1/jobs/matched")
    assert response.status_code == status.HTTP_404_NOT_FOUND


def test_review_job_flow(authenticated_client, db_session, sample_job_data):
    """Test approving, skipping, and resetting a job review status"""
    job = Job(**sample_job_data)
    db_session.add(job)
    db_session.commit()
    db_session.refresh(job)

    approve_response = authenticated_client.post(f"/api/v1/jobs/{job.id}/review", json={"action": "approve"})
    assert approve_response.status_code == status.HTTP_200_OK
    approve_data = approve_response.json()
    assert approve_data["review_status"] == "approved"
    assert approve_data["reviewed_by_id"] is not None

    skip_response = authenticated_client.post(f"/api/v1/jobs/{job.id}/review", json={"action": "skip"})
    assert skip_response.status_code == status.HTTP_200_OK
    skip_data = skip_response.json()
    assert skip_data["review_status"] == "skipped"

    reset_response = authenticated_client.post(f"/api/v1/jobs/{job.id}/review", json={"action": "reset"})
    assert reset_response.status_code == status.HTTP_200_OK
    reset_data = reset_response.json()
    assert reset_data["review_status"] == "pending"
    assert reset_data["reviewed_by_id"] is None


def test_review_stats_endpoint(authenticated_client, db_session, sample_job_data):
    """Test aggregated review stats"""
    for idx, review_state in enumerate(["pending", "approved", "skipped", "approved"]):
        job = Job(**{**sample_job_data, "source_url": f"https://example.com/job/{idx+10}"})
        job.review_status = review_state
        db_session.add(job)
    db_session.commit()

    response = authenticated_client.get("/api/v1/jobs/review-stats")
    assert response.status_code == status.HTTP_200_OK
    data = response.json()
    assert data["total"] >= 4
    assert data["approved"] >= 2
    assert data["skipped"] >= 1

