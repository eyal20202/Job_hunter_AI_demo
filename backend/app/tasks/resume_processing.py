"""
Celery tasks for resume processing
"""
from celery import Task
from app.celery_app import celery_app
from loguru import logger


@celery_app.task(bind=True, name="process_resume")
def process_resume_task(self: Task, resume_id: int):
    """Process resume for better parsing (can be used for re-parsing)"""
    # This can be used for async resume processing if needed
    logger.info(f"Processing resume {resume_id}")
    return {"status": "processed", "resume_id": resume_id}

