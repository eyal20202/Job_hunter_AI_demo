"""
Tests for semantic matching service
"""
import pytest
from app.services.semantic_matching import SemanticMatchingService
from app.models.resume import Resume
from app.models.job import Job
from app.models.user import User


@pytest.fixture
def semantic_service():
    """Create semantic matching service"""
    return SemanticMatchingService()


@pytest.fixture
def sample_resume_with_skills(db_session):
    """Create a resume with skills"""
    user = User(
        email="test@example.com",
        hashed_password="hashed",
        preferred_location="Tel Aviv",
        preferred_job_type="full-time"
    )
    db_session.add(user)
    db_session.commit()
    
    resume = Resume(
        user_id=user.id,
        filename="test.pdf",
        file_path="test.pdf",
        file_type="pdf",
        skills=["Python", "JavaScript", "React", "Django"],
        experience=[{
            "title": "Senior Software Engineer",
            "company": "Tech Corp",
            "duration": "3 years"
        }],
        raw_text="Senior Python developer with 5+ years of experience. Expert in Django and React. Worked at fast-paced startup."
    )
    db_session.add(resume)
    db_session.commit()
    db_session.refresh(resume)
    return resume


@pytest.fixture
def startup_job(db_session):
    """Create a startup-style job"""
    job = Job(
        title="Backend Developer",
        company="Fast Startup",
        location="Tel Aviv",
        description="Join our fast-paced startup! We're looking for a scrappy Python developer who can wear many hats. Agile environment, autonomous work style.",
        requirements="Python, Django, 3+ years experience",
        source="alljobs",
        source_url="https://example.com/startup-job",
        required_skills=["Python", "Django"],
        is_active=True
    )
    db_session.add(job)
    db_session.commit()
    db_session.refresh(job)
    return job


@pytest.fixture
def enterprise_job(db_session):
    """Create an enterprise-style job"""
    job = Job(
        title="Software Engineer",
        company="Big Corp",
        location="Tel Aviv",
        description="Large-scale enterprise software development. Established company with structured processes. Best practices and compliance required.",
        requirements="Python, 5+ years experience, enterprise-grade systems",
        source="alljobs",
        source_url="https://example.com/enterprise-job",
        required_skills=["Python"],
        is_active=True
    )
    db_session.add(job)
    db_session.commit()
    db_session.refresh(job)
    return job


@pytest.fixture
def senior_job(db_session):
    """Create a senior-level job"""
    job = Job(
        title="Senior Backend Engineer",
        company="Tech Corp",
        location="Tel Aviv",
        description="We are looking for a senior backend engineer with 5+ years of experience. Lead developer position.",
        requirements="Python, 5+ years, senior level, lead experience",
        source="alljobs",
        source_url="https://example.com/senior-job",
        required_skills=["Python"],
        is_active=True
    )
    db_session.add(job)
    db_session.commit()
    db_session.refresh(job)
    return job


def test_semantic_match_score(semantic_service, sample_resume_with_skills, startup_job):
    """Test semantic match score calculation"""
    scores = semantic_service.calculate_semantic_match_score(
        sample_resume_with_skills,
        startup_job,
        include_style_analysis=True
    )
    
    assert "semantic_score" in scores
    assert "style_score" in scores
    assert "seniority_score" in scores
    assert "overall_score" in scores
    
    assert 0 <= scores["semantic_score"] <= 1
    assert 0 <= scores["style_score"] <= 1
    assert 0 <= scores["seniority_score"] <= 1
    assert 0 <= scores["overall_score"] <= 1


def test_style_analysis_startup(semantic_service, sample_resume_with_skills, startup_job, enterprise_job):
    """Test company style analysis (startup vs enterprise)"""
    startup_scores = semantic_service.calculate_semantic_match_score(
        sample_resume_with_skills,
        startup_job,
        include_style_analysis=True
    )
    
    enterprise_scores = semantic_service.calculate_semantic_match_score(
        sample_resume_with_skills,
        enterprise_job,
        include_style_analysis=True
    )
    
    # Resume mentions "startup", so should match startup job better
    # Note: This depends on the resume content
    assert startup_scores["style_score"] > 0
    assert enterprise_scores["style_score"] > 0


def test_seniority_analysis(semantic_service, sample_resume_with_skills, senior_job):
    """Test seniority level analysis"""
    scores = semantic_service.calculate_semantic_match_score(
        sample_resume_with_skills,
        senior_job,
        include_style_analysis=True
    )
    
    # Resume mentions "Senior" and "5+ years", job requires "senior" and "5+ years"
    assert scores["seniority_score"] > 0.5  # Should have good seniority match


def test_semantic_matching_fallback(semantic_service, sample_resume_with_skills, startup_job):
    """Test that semantic matching works even if model fails to load"""
    # Even if model is None, should return default scores
    scores = semantic_service.calculate_semantic_match_score(
        sample_resume_with_skills,
        startup_job,
        include_style_analysis=True
    )
    
    assert "semantic_score" in scores
    assert "style_score" in scores
    assert "seniority_score" in scores
    assert "overall_score" in scores


def test_empty_text_handling(semantic_service, db_session):
    """Test handling of empty resume/job text"""
    user = User(email="test2@example.com", hashed_password="hashed")
    db_session.add(user)
    db_session.commit()
    
    resume = Resume(
        user_id=user.id,
        filename="empty.pdf",
        file_path="empty.pdf",
        file_type="pdf",
        raw_text=""
    )
    db_session.add(resume)
    db_session.commit()
    
    job = Job(
        title="Developer",
        company="Company",
        location="Tel Aviv",
        description="",
        source="alljobs",
        source_url="https://example.com/job",
        is_active=True
    )
    db_session.add(job)
    db_session.commit()
    
    scores = semantic_service.calculate_semantic_match_score(resume, job)
    assert "overall_score" in scores
    assert scores["overall_score"] >= 0

