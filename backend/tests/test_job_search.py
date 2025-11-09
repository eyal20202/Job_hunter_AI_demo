"""
Tests for job search and scraping
"""
import pytest
from fastapi import status
from app.models.job import Job
from app.models.resume import Resume
from app.services.job_scraper import JobScraperService
from app.models.job_search import JobSearchHistory


def test_search_jobs_by_query(authenticated_client, db_session):
    """Test searching jobs by query (backend/BACKEND)"""
    # Create test jobs
    job1 = Job(
        title="Backend Developer",
        company="Tech Corp",
        location="Tel Aviv",
        description="Looking for backend developer with Python experience",
        source="alljobs",
        source_url="https://example.com/job1",
        is_active=True
    )
    job2 = Job(
        title="Frontend Developer",
        company="Web Inc",
        location="Haifa",
        description="React and Vue.js developer needed",
        source="jobmaster",
        source_url="https://example.com/job2",
        is_active=True
    )
    job3 = Job(
        title="Full Stack Developer",
        company="StartupXYZ",
        location="Tel Aviv",
        description="Backend and frontend skills required",
        source="alljobs",
        source_url="https://example.com/job3",
        is_active=True
    )
    db_session.add_all([job1, job2, job3])
    db_session.commit()
    
    # Search for "backend" (case-insensitive)
    response = authenticated_client.get("/api/v1/jobs/?search=backend")
    assert response.status_code == status.HTTP_200_OK
    data = response.json()
    assert data["total"] >= 2  # Should find job1 and job3
    assert any("Backend" in job["title"] for job in data["items"])
    
    # Search for "BACKEND" (uppercase)
    response = authenticated_client.get("/api/v1/jobs/?search=BACKEND")
    assert response.status_code == status.HTTP_200_OK
    data = response.json()
    assert data["total"] >= 2


def test_search_jobs_by_source(authenticated_client, db_session):
    """Test filtering jobs by source"""
    job1 = Job(
        title="Developer",
        company="Company1",
        location="Tel Aviv",
        description="Test job",
        source="alljobs",
        source_url="https://example.com/job1",
        is_active=True
    )
    job2 = Job(
        title="Developer",
        company="Company2",
        location="Haifa",
        description="Test job",
        source="jobmaster",
        source_url="https://example.com/job2",
        is_active=True
    )
    db_session.add_all([job1, job2])
    db_session.commit()
    
    # Filter by source
    response = authenticated_client.get("/api/v1/jobs/?source=alljobs")
    assert response.status_code == status.HTTP_200_OK
    data = response.json()
    assert data["total"] >= 1
    assert all(job["source"] == "alljobs" for job in data["items"])


def test_trigger_job_scraping(authenticated_client, db_session):
    """Test triggering job scraping"""
    scrape_data = {
        "source": "alljobs",
        "search_query": "backend developer",
        "location": "Israel"
    }
    
    response = authenticated_client.post("/api/v1/jobs/scrape", json=scrape_data)
    assert response.status_code == status.HTTP_200_OK
    data = response.json()
    assert data["status"] == "initiated"
    assert "task_id" in data
    assert "search_id" in data
    
    # Verify search history was created
    search_history = db_session.query(JobSearchHistory).filter(
        JobSearchHistory.id == data["search_id"]
    ).first()
    assert search_history is not None
    assert search_history.search_query == "backend developer"
    assert search_history.source == "alljobs"
    assert search_history.status == "running"


def test_get_search_history(authenticated_client, db_session):
    """Test getting job search history"""
    # Get current user
    user_response = authenticated_client.get("/api/v1/auth/me")
    user_id = user_response.json()["id"]
    
    # Create search history records
    search1 = JobSearchHistory(
        user_id=user_id,
        search_query="backend developer",
        location="Israel",
        source="alljobs",
        status="completed",
        jobs_found=10,
        jobs_saved=8
    )
    search2 = JobSearchHistory(
        user_id=user_id,
        search_query="frontend developer",
        location="Tel Aviv",
        source="jobmaster",
        status="completed",
        jobs_found=5,
        jobs_saved=5
    )
    db_session.add_all([search1, search2])
    db_session.commit()
    
    # Get search history
    response = authenticated_client.get("/api/v1/jobs/search-history")
    assert response.status_code == status.HTTP_200_OK
    data = response.json()
    assert len(data) >= 2
    assert any(s["search_query"] == "backend developer" for s in data)
    assert any(s["search_query"] == "frontend developer" for s in data)


def test_search_history_stats(authenticated_client, db_session):
    """Test search history statistics"""
    user_response = authenticated_client.get("/api/v1/auth/me")
    user_id = user_response.json()["id"]
    
    # Create search history with stats
    search = JobSearchHistory(
        user_id=user_id,
        search_query="python developer",
        location="Israel",
        source="alljobs",
        status="completed",
        jobs_found=15,
        jobs_saved=12
    )
    db_session.add(search)
    db_session.commit()
    
    # Get search history
    response = authenticated_client.get("/api/v1/jobs/search-history")
    assert response.status_code == status.HTTP_200_OK
    data = response.json()
    search_record = next((s for s in data if s["search_query"] == "python developer"), None)
    assert search_record is not None
    assert search_record["jobs_found"] == 15
    assert search_record["jobs_saved"] == 12
    assert search_record["status"] == "completed"


def test_search_jobs_pagination(authenticated_client, db_session):
    """Test job search pagination"""
    # Create multiple jobs
    jobs = []
    for i in range(25):
        job = Job(
            title=f"Developer {i}",
            company=f"Company {i}",
            location="Tel Aviv",
            description="Test job",
            source="alljobs",
            source_url=f"https://example.com/job{i}",
            is_active=True
        )
        jobs.append(job)
    db_session.add_all(jobs)
    db_session.commit()
    
    # Get first page
    response = authenticated_client.get("/api/v1/jobs/?skip=0&limit=10")
    assert response.status_code == status.HTTP_200_OK
    data = response.json()
    assert data["total"] >= 25
    assert len(data["items"]) == 10
    assert data["skip"] == 0
    assert data["limit"] == 10
    
    # Get second page
    response = authenticated_client.get("/api/v1/jobs/?skip=10&limit=10")
    assert response.status_code == status.HTTP_200_OK
    data = response.json()
    assert len(data["items"]) == 10
    assert data["skip"] == 10


def test_search_jobs_combined_filters(authenticated_client, db_session):
    """Test searching with multiple filters"""
    job1 = Job(
        title="Backend Developer",
        company="Tech Corp",
        location="Tel Aviv",
        description="Python backend developer",
        job_type="full-time",
        source="alljobs",
        source_url="https://example.com/job1",
        is_active=True
    )
    job2 = Job(
        title="Frontend Developer",
        company="Web Inc",
        location="Tel Aviv",
        description="React developer",
        job_type="part-time",
        source="alljobs",
        source_url="https://example.com/job2",
        is_active=True
    )
    db_session.add_all([job1, job2])
    db_session.commit()
    
    # Search with multiple filters
    response = authenticated_client.get("/api/v1/jobs/?search=backend&location=Tel Aviv&job_type=full-time")
    assert response.status_code == status.HTTP_200_OK
    data = response.json()
    assert data["total"] >= 1
    assert all("backend" in job["title"].lower() for job in data["items"])
    assert all("tel aviv" in job["location"].lower() for job in data["items"])


def test_resume_search_requires_resume(authenticated_client):
    """Resume-based search should fail without an active resume"""
    response = authenticated_client.post(
        "/api/v1/jobs/resume-search",
        json={
            "sources": ["remotive"],
            "search_query": "python developer",
            "max_keywords": 5,
            "per_source_limit": 5,
        },
    )
    assert response.status_code == status.HTTP_400_BAD_REQUEST
    assert "resume" in response.json()["detail"].lower()


def test_resume_search_success(authenticated_client, db_session, monkeypatch):
    """Test resume-driven live search"""
    user_id = authenticated_client.get("/api/v1/auth/me").json()["id"]

    resume = Resume(
        user_id=user_id,
        filename="cv.pdf",
        file_path="resumes/1/cv.pdf",
        file_type="pdf",
        skills=["Python", "FastAPI", "AWS"],
        raw_text="Experienced backend engineer with Python and FastAPI",
        is_active=1,
    )
    db_session.add(resume)
    db_session.commit()

    fake_jobs = [
        {
            "title": "Senior Python Developer",
            "company": "CloudX",
            "location": "Remote",
            "description": "Work with FastAPI and AWS",
            "requirements": "Python, FastAPI, AWS",
            "job_type": "full-time",
            "source": "remotive",
            "source_url": "https://remotive.com/positions/123",
            "application_url": "https://remotive.com/positions/123/apply",
            "posted_date": "2024-11-10T10:00:00Z",
            "required_skills": ["Python", "FastAPI"],
            "required_experience": {"level": "senior"},
            "match_score": 95.0,
            "excluded_terms": [],
        }
    ]

    def fake_scrape(self, source, search_query, location=None, max_results=50):
        assert source == "remotive"
        assert "python" in search_query.lower()
        return fake_jobs

    monkeypatch.setattr(JobScraperService, "scrape", fake_scrape, raising=False)

    response = authenticated_client.post(
        "/api/v1/jobs/resume-search",
        json={
            "sources": ["remotive"],
            "search_query": "Python Engineer",
            "max_keywords": 3,
            "per_source_limit": 10,
        },
    )

    assert response.status_code == status.HTTP_200_OK
    data = response.json()
    assert data["total"] == 1
    assert data["items"][0]["title"] == "Senior Python Developer"
    assert data["metadata"]["sources"] == ["remotive"]
    assert "python" in " ".join(data["metadata"]["keywords"]).lower()

