"""
Utility script to trigger live job search from within the backend container.

Usage:
    docker-compose exec backend python scripts/run_live_search.py
"""
from app.core.database import SessionLocal
from app.models.user import User
from app.models.resume import Resume
from app.services.live_job_search import LiveJobSearchService


def ensure_demo_user(session):
    user = session.query(User).filter_by(email="demo@example.com").first()
    if not user:
        user = User(
            email="demo@example.com",
            hashed_password="demo",
            is_active=True,
        )
        session.add(user)
        session.commit()
        session.refresh(user)
    return user


def ensure_demo_resume(session, user):
    resume = session.query(Resume).filter_by(user_id=user.id).first()
    if not resume:
        resume = Resume(
            user_id=user.id,
            filename="demo.pdf",
            file_path="demo.pdf",
            file_type="pdf",
            skills=["Python", "AWS", "React", "FastAPI"],
            experience=[
                {
                    "title": "Senior Backend Engineer",
                    "company": "Tech Corp",
                    "duration": "5+ years",
                }
            ],
            raw_text="Senior backend engineer with extensive experience in Python, AWS, and React. Looking for Israel based opportunities.",
        )
        session.add(resume)
        session.commit()
        session.refresh(resume)
    return resume


def run():
    session = SessionLocal()
    try:
        user = ensure_demo_user(session)
        ensure_demo_resume(session, user)

        live_search_service = LiveJobSearchService(session)
        result = live_search_service.search_using_resume(
            user=user,
            sources=[
                "remotive",
                "arbeitnow",
                "remoteok",
                "themuse",
                "linkedin",
                "medulla",
                "startup_israel",
                "adzuna",
            ],
            location="Israel",
            max_keywords=5,
            per_source_limit=25,
            include_resume_keywords=True,
        )
        metadata = result.get("metadata", {})
        print(
            f"Collected {metadata.get('jobs_collected')} jobs from "
            f"{', '.join(metadata.get('sources', []))}"
        )
        print(f"Saved {result.get('total')} jobs into the database.")
    finally:
        session.close()


if __name__ == "__main__":
    run()

