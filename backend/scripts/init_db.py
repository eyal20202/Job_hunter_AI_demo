"""
Initialize database - create tables
"""
import sys
import os

# Add parent directory to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from sqlalchemy import text

from app.core.database import Base, engine
from app.models import User, Resume, Job, JobApplication, JobSearchHistory, JobSearchSession


def init_db():
    """Create all tables"""
    Base.metadata.create_all(bind=engine)
    with engine.begin() as connection:
        connection.execute(
            text(
                """
                ALTER TABLE job_applications
                ADD COLUMN IF NOT EXISTS priority VARCHAR(20) DEFAULT 'medium';
                """
            )
        )
        connection.execute(
            text(
                """
                ALTER TABLE job_applications
                ADD COLUMN IF NOT EXISTS resume_submitted_at TIMESTAMPTZ NULL;
                """
            )
        )
        connection.execute(
            text(
                """
                ALTER TABLE job_applications
                ADD COLUMN IF NOT EXISTS next_interview_at TIMESTAMPTZ NULL;
                """
            )
        )
        connection.execute(
            text(
                """
                ALTER TABLE job_applications
                ADD COLUMN IF NOT EXISTS additional_details TEXT NULL;
                """
            )
        )
        connection.execute(
            text(
                """
                UPDATE job_applications
                SET priority = 'medium'
                WHERE priority IS NULL;
                """
            )
        )
        connection.execute(
            text(
                """
                ALTER TABLE jobs
                ADD COLUMN IF NOT EXISTS review_status VARCHAR(20) DEFAULT 'pending';
                """
            )
        )
        connection.execute(
            text(
                """
                ALTER TABLE jobs
                ALTER COLUMN review_status SET DEFAULT 'pending';
                """
            )
        )
        connection.execute(
            text(
                """
                UPDATE jobs
                SET review_status = 'pending'
                WHERE review_status IS NULL;
                """
            )
        )
        connection.execute(
            text(
                """
                ALTER TABLE jobs
                ADD COLUMN IF NOT EXISTS reviewed_at TIMESTAMPTZ NULL;
                """
            )
        )
        connection.execute(
            text(
                """
                ALTER TABLE jobs
                ADD COLUMN IF NOT EXISTS reviewed_by_id INTEGER NULL;
                """
            )
        )
        connection.execute(
            text(
                """
                ALTER TABLE jobs
                ALTER COLUMN location TYPE VARCHAR(1024);
                """
            )
        )
        connection.execute(
            text(
                """
                ALTER TABLE jobs
                ADD COLUMN IF NOT EXISTS match_score DOUBLE PRECISION NULL;
                """
            )
        )
        connection.execute(
            text(
                """
                ALTER TABLE jobs
                ADD COLUMN IF NOT EXISTS matched_required JSONB DEFAULT '[]'::jsonb;
                """
            )
        )
        connection.execute(
            text(
                """
                ALTER TABLE jobs
                ADD COLUMN IF NOT EXISTS matched_preferred JSONB DEFAULT '[]'::jsonb;
                """
            )
        )
        connection.execute(
            text(
                """
                ALTER TABLE jobs
                ADD COLUMN IF NOT EXISTS matched_job_types JSONB DEFAULT '[]'::jsonb;
                """
            )
        )
        connection.execute(
            text(
                """
                ALTER TABLE jobs
                ADD COLUMN IF NOT EXISTS matched_locations JSONB DEFAULT '[]'::jsonb;
                """
            )
        )
        connection.execute(
            text(
                """
                ALTER TABLE jobs
                ADD COLUMN IF NOT EXISTS excluded_terms JSONB DEFAULT '[]'::jsonb;
                """
            )
        )
        connection.execute(
            text(
                """
                CREATE TABLE IF NOT EXISTS job_search_sessions (
                    id SERIAL PRIMARY KEY,
                    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
                    status VARCHAR(50) DEFAULT 'pending',
                    started_at TIMESTAMPTZ DEFAULT NOW(),
                    finished_at TIMESTAMPTZ NULL,
                    last_run_at TIMESTAMPTZ NULL,
                    next_run_at TIMESTAMPTZ NULL,
                    total_jobs_found INTEGER DEFAULT 0,
                    total_jobs_saved INTEGER DEFAULT 0,
                    sources JSONB DEFAULT '[]'::jsonb,
                    keywords JSONB DEFAULT '[]'::jsonb,
                    error_message VARCHAR(500) NULL,
                    schedule JSONB DEFAULT '{}'::jsonb,
                    automation_enabled BOOLEAN DEFAULT FALSE,
                    min_match_score DOUBLE PRECISION DEFAULT 70.0,
                    max_applications_per_run INTEGER DEFAULT 10
                );
                """
            )
        )
        connection.execute(
            text(
                """
                ALTER TABLE job_search_sessions
                ADD COLUMN IF NOT EXISTS user_id INTEGER NULL;
                """
            )
        )
        connection.execute(
            text(
                """
                DO $$
                BEGIN
                    IF NOT EXISTS (
                        SELECT 1
                        FROM information_schema.table_constraints
                        WHERE table_name = 'job_search_sessions'
                        AND constraint_name = 'job_search_sessions_user_id_fkey'
                    ) THEN
                        ALTER TABLE job_search_sessions
                        ADD CONSTRAINT job_search_sessions_user_id_fkey
                        FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE;
                    END IF;
                END
                $$;
                """
            )
        )
        connection.execute(
            text(
                """
                ALTER TABLE job_search_sessions
                ADD COLUMN IF NOT EXISTS last_run_at TIMESTAMPTZ NULL;
                """
            )
        )
        connection.execute(
            text(
                """
                ALTER TABLE job_search_sessions
                ADD COLUMN IF NOT EXISTS next_run_at TIMESTAMPTZ NULL;
                """
            )
        )
    print("Database tables created successfully!")

if __name__ == "__main__":
    init_db()

