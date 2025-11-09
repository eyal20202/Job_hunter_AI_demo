"""
Celery tasks for job scraping
"""
from celery import Task
from sqlalchemy.orm import Session
from datetime import datetime
from app.celery_app import celery_app
from app.core.database import SessionLocal
from app.models.job import Job
from app.models.job_search import JobSearchHistory
from app.services.job_scraper import JobScraperService
from app.services.elasticsearch_service import ElasticsearchService
from app.core.search_config import JOB_SEARCH_CONFIG
from loguru import logger


@celery_app.task(bind=True, name="scrape_jobs")
def scrape_jobs_task(self: Task, source: str, search_query: str, location: str = "Israel", search_history_id: int = None):
    """Scrape jobs from a specific source"""
    db: Session = SessionLocal()
    scraper = JobScraperService()
    es_service = ElasticsearchService()
    search_history = None
    
    try:
        # Get search history if provided
        if search_history_id:
            search_history = db.query(JobSearchHistory).filter(
                JobSearchHistory.id == search_history_id
            ).first()
            if search_history:
                search_history.status = "running"
                db.commit()
        
        jobs_data = scraper.scrape(source, search_query, location)
        
        jobs_found = len(jobs_data)
        
        # Save jobs to database and ElasticSearch
        saved_count = 0
        for job_data in jobs_data:
            try:
                # Check if job already exists (deduplication)
                existing_job = db.query(Job).filter(Job.source_url == job_data.get("source_url")).first()

                if existing_job:
                    for key, value in job_data.items():
                        setattr(existing_job, key, value)
                    db.commit()
                    es_service.index_job(existing_job)
                else:
                    if db.query(Job).filter(Job.source == job_data.get("source"), Job.title == job_data.get("title"), Job.company == job_data.get("company"), Job.location == job_data.get("location"), Job.posted_date == job_data.get("posted_date")).first():
                        continue

                    job = Job(**job_data)
                    db.add(job)
                    db.commit()
                    db.refresh(job)

                    es_service.index_job(job)
                    saved_count += 1

            except Exception as e:
                logger.error(f"Error saving job: {e}")
                db.rollback()
                continue
        
        # Update search history
        if search_history:
            search_history.jobs_found = jobs_found
            search_history.jobs_saved = saved_count
            search_history.status = "completed"
            search_history.completed_at = datetime.now()
            db.commit()
        
        logger.info(f"Scraped and saved {saved_count} jobs from {source} (found: {jobs_found})")
        return {"status": "success", "saved_count": saved_count, "jobs_found": jobs_found, "source": source}
    
    except Exception as e:
        logger.error(f"Error in scrape_jobs_task: {e}")
        
        # Update search history with error
        if search_history:
            search_history.status = "failed"
            search_history.error_message = str(e)[:500]  # Limit error message length
            search_history.completed_at = datetime.now()
            db.commit()
        
        raise
    
    finally:
        db.close()


@celery_app.task(name="scrape_all_sources")
def scrape_all_sources_task(search_query: str = "software engineer", location: str = "Israel"):
    """Scrape jobs from all sources"""
    sources = JOB_SEARCH_CONFIG.platforms or [
        "alljobs",
        "jobmaster",
        "remotive",
        "arbeitnow",
        "remoteok",
        "themuse",
        "linkedin",
        "medulla",
        "startup_israel",
        "adzuna",
    ]
    
    for source in sources:
        scrape_jobs_task.delay(source, search_query, location)
    
    return {"status": "initiated", "sources": sources}

