"""
Tests for services
"""
import pytest
from app.services.skill_extractor import SkillExtractor
from app.services.job_matching import JobMatchingService
from app.models.resume import Resume
from app.models.job import Job
from app.models.user import User


def test_skill_extractor():
    """Test skill extraction from text"""
    extractor = SkillExtractor()
    
    text = "We are looking for a Python developer with experience in Django and React. Knowledge of PostgreSQL and Redis is required."
    skills = extractor.extract_skills_from_text(text)
    
    assert "Python" in skills
    assert "Django" in skills
    assert "React" in skills
    assert "Postgresql" in skills or "PostgreSQL" in skills
    assert "Redis" in skills


def test_experience_extraction():
    """Test experience requirement extraction"""
    extractor = SkillExtractor()
    
    text = "We require 3+ years of experience in software development. Senior level position."
    experience = extractor.extract_experience_requirements(text)
    
    assert "min_years" in experience
    assert experience["min_years"] == 3
    assert experience["level"] == "senior"


def test_job_matching_score(db_session):
    """Test job matching score calculation"""
    # Create test user
    user = User(
        email="test@example.com",
        hashed_password="hashed",
        preferred_location="Tel Aviv",
        preferred_job_type="full-time"
    )
    db_session.add(user)
    db_session.commit()
    
    # Create test resume
    resume = Resume(
        user_id=user.id,
        filename="test.pdf",
        file_path="test.pdf",
        file_type="pdf",
        skills=["Python", "JavaScript", "React"],
        experience=[{"title": "Software Engineer", "years": 3}],
        raw_text="Python JavaScript React developer with 3 years of experience"
    )
    db_session.add(resume)
    db_session.commit()
    
    # Create test job
    job = Job(
        title="Python Developer",
        company="Test Company",
        location="Tel Aviv",
        description="Looking for Python developer",
        requirements="Python, React, 2+ years experience",
        source="test",
        source_url="https://example.com/job/1",
        required_skills=["Python", "React"],
        required_experience={"level": "mid", "min_years": 2}
    )
    db_session.add(job)
    db_session.commit()
    
    # Calculate match score
    matching_service = JobMatchingService()
    score = matching_service.calculate_match_score(resume, job)
    
    assert 0 <= score <= 100
    assert score > 50  # Should have good match

