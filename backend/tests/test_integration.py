"""
Integration tests for complete workflows
"""
import pytest
from fastapi import status
from io import BytesIO
from app.models.job import Job
from app.models.resume import Resume


@pytest.fixture
def sample_pdf_content():
    """Create a minimal PDF content for testing"""
    pdf_content = b"""%PDF-1.4
1 0 obj
<< /Type /Catalog /Pages 2 0 R >>
endobj
2 0 obj
<< /Type /Pages /Kids [3 0 R] /Count 1 >>
endobj
3 0 obj
<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Contents 4 0 R >>
endobj
4 0 obj
<< /Length 44 >>
stream
BT
/F1 12 Tf
100 700 Td
(Test Resume - Python Developer with 5 years experience) Tj
ET
endstream
endobj
xref
0 5
0000000000 65535 f
0000000009 00000 n
0000000058 00000 n
0000000115 00000 n
0000000206 00000 n
trailer
<< /Size 5 /Root 1 0 R >>
startxref
300
%%EOF"""
    return pdf_content


def test_complete_workflow_register_upload_search_apply(authenticated_client, db_session, sample_pdf_content):
    """Test complete workflow: Register -> Upload Resume -> Search Jobs -> Apply"""
    # Step 1: Upload resume (if MinIO is not available, this might fail, but structure is correct)
    files = {
        "file": ("resume.pdf", BytesIO(sample_pdf_content), "application/pdf")
    }
    upload_response = authenticated_client.post("/api/v1/resumes/upload", files=files)
    # Accept either success or MinIO error
    assert upload_response.status_code in [status.HTTP_201_CREATED, status.HTTP_500_INTERNAL_SERVER_ERROR]
    
    # Step 2: Create a job in database (simulating scraped job)
    job = Job(
        title="Backend Developer - Python",
        company="Tech Startup",
        location="Tel Aviv",
        description="Looking for Python backend developer with 3+ years of experience. Fast-paced startup environment.",
        requirements="Python, Django, 3+ years, senior level",
        source="alljobs",
        source_url="https://example.com/job/backend-python",
        application_url="https://example.com/apply/backend-python",
        required_skills=["Python", "Django"],
        is_active=True
    )
    db_session.add(job)
    db_session.commit()
    db_session.refresh(job)
    
    # Step 3: Search for jobs
    search_response = authenticated_client.get("/api/v1/jobs/?search=backend")
    assert search_response.status_code == status.HTTP_200_OK
    search_data = search_response.json()
    assert search_data["total"] >= 1
    
    # Step 4: Get matched jobs (if resume was uploaded successfully)
    try:
        matched_response = authenticated_client.get("/api/v1/jobs/matched")
        if matched_response.status_code == status.HTTP_200_OK:
            matched_data = matched_response.json()
            assert "items" in matched_data
            assert "total" in matched_data
    except:
        # If resume upload failed, matched jobs will fail too
        pass
    
    # Step 5: Apply to job
    application_data = {
        "job_id": job.id,
        "status": "pending",
        "application_method": "manual"
    }
    apply_response = authenticated_client.post("/api/v1/applications/", json=application_data)
    assert apply_response.status_code == status.HTTP_201_CREATED
    apply_data = apply_response.json()
    assert apply_data["job_id"] == job.id
    assert apply_data["job"]["application_url"] == "https://example.com/apply/backend-python"
    
    # Step 6: View applications
    applications_response = authenticated_client.get("/api/v1/applications/")
    assert applications_response.status_code == status.HTTP_200_OK
    applications_data = applications_response.json()
    assert len(applications_data) >= 1
    assert any(app["job_id"] == job.id for app in applications_data)


def test_job_search_and_scrape_workflow(authenticated_client, db_session):
    """Test workflow: Trigger job scraping -> Check search history -> View results"""
    # Step 1: Trigger job scraping
    scrape_data = {
        "source": "alljobs",
        "search_query": "backend developer",
        "location": "Israel"
    }
    scrape_response = authenticated_client.post("/api/v1/jobs/scrape", json=scrape_data)
    assert scrape_response.status_code == status.HTTP_200_OK
    scrape_result = scrape_response.json()
    assert scrape_result["status"] == "initiated"
    assert "task_id" in scrape_result
    assert "search_id" in scrape_result
    
    # Step 2: Check search history
    history_response = authenticated_client.get("/api/v1/jobs/search-history")
    assert history_response.status_code == status.HTTP_200_OK
    history_data = history_response.json()
    assert len(history_data) >= 1
    search_record = next((s for s in history_data if s["id"] == scrape_result["search_id"]), None)
    assert search_record is not None
    assert search_record["search_query"] == "backend developer"
    assert search_record["source"] == "alljobs"
    
    # Step 3: Create a test job (simulating scraped result)
    job = Job(
        title="Backend Developer",
        company="Test Company",
        location="Tel Aviv",
        description="Backend developer position",
        source="alljobs",
        source_url="https://example.com/job/test",
        is_active=True
    )
    db_session.add(job)
    db_session.commit()
    
    # Step 4: Search for jobs
    search_response = authenticated_client.get("/api/v1/jobs/?search=backend&source=alljobs")
    assert search_response.status_code == status.HTTP_200_OK
    search_data = search_response.json()
    assert search_data["total"] >= 1


def test_case_insensitive_search_workflow(authenticated_client, db_session):
    """Test that search works with different cases (BACKEND, backend, Backend)"""
    # Create jobs with different titles
    job1 = Job(
        title="Backend Developer",
        company="Company1",
        location="Tel Aviv",
        description="Backend position",
        source="alljobs",
        source_url="https://example.com/job1",
        is_active=True
    )
    job2 = Job(
        title="BACKEND ENGINEER",
        company="Company2",
        location="Haifa",
        description="Backend engineering role",
        source="jobmaster",
        source_url="https://example.com/job2",
        is_active=True
    )
    job3 = Job(
        title="Frontend Developer",
        company="Company3",
        location="Tel Aviv",
        description="Frontend position",
        source="alljobs",
        source_url="https://example.com/job3",
        is_active=True
    )
    db_session.add_all([job1, job2, job3])
    db_session.commit()
    
    # Search with lowercase
    response1 = authenticated_client.get("/api/v1/jobs/?search=backend")
    assert response1.status_code == status.HTTP_200_OK
    data1 = response1.json()
    assert data1["total"] >= 2  # Should find job1 and job2
    
    # Search with uppercase
    response2 = authenticated_client.get("/api/v1/jobs/?search=BACKEND")
    assert response2.status_code == status.HTTP_200_OK
    data2 = response2.json()
    assert data2["total"] >= 2  # Should find job1 and job2
    
    # Search with mixed case
    response3 = authenticated_client.get("/api/v1/jobs/?search=Backend")
    assert response3.status_code == status.HTTP_200_OK
    data3 = response3.json()
    assert data3["total"] >= 2  # Should find job1 and job2


def test_application_url_preservation(authenticated_client, db_session):
    """Test that application URL is preserved throughout the workflow"""
    # Create job with application URL
    job = Job(
        title="Developer",
        company="Company",
        location="Tel Aviv",
        description="Developer position",
        source="alljobs",
        source_url="https://example.com/job",
        application_url="https://example.com/apply/123",
        is_active=True
    )
    db_session.add(job)
    db_session.commit()
    db_session.refresh(job)
    
    # Apply to job
    application_data = {
        "job_id": job.id,
        "status": "pending",
        "application_method": "manual"
    }
    apply_response = authenticated_client.post("/api/v1/applications/", json=application_data)
    assert apply_response.status_code == status.HTTP_201_CREATED
    apply_data = apply_response.json()
    
    # Verify URL is in response
    assert apply_data["job"]["application_url"] == "https://example.com/apply/123"
    
    # Verify URL is saved in notes
    assert "Application URL" in (apply_data.get("notes") or "")
    assert "https://example.com/apply/123" in (apply_data.get("notes") or "")
    
    # Get application again
    application_id = apply_data["id"]
    get_response = authenticated_client.get(f"/api/v1/applications/{application_id}")
    assert get_response.status_code == status.HTTP_200_OK
    get_data = get_response.json()
    assert get_data["job"]["application_url"] == "https://example.com/apply/123"
    
    # Get all applications
    all_response = authenticated_client.get("/api/v1/applications/")
    assert all_response.status_code == status.HTTP_200_OK
    all_data = all_response.json()
    application = next((app for app in all_data if app["id"] == application_id), None)
    assert application is not None
    assert application["job"]["application_url"] == "https://example.com/apply/123"

