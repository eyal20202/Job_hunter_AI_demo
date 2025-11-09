"""
Application configuration using Pydantic settings
"""
from pydantic_settings import BaseSettings
from typing import List, Optional
from functools import lru_cache


class Settings(BaseSettings):
    """Application settings"""
    
    # Application
    APP_NAME: str = "Personal Job Hunter AI"
    DEBUG: bool = True
    ENVIRONMENT: str = "development"
    API_V1_PREFIX: str = "/api/v1"
    
    # Security
    SECRET_KEY: str
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30
    
    # CORS
    CORS_ORIGINS: List[str] = [
        "http://localhost:3000",
        "http://localhost:80",
        "http://127.0.0.1:3000",
    ]
    ALLOWED_HOSTS: List[str] = ["localhost", "127.0.0.1", "0.0.0.0"]
    
    # Database
    DATABASE_URL: str
    
    # Redis
    REDIS_URL: str = "redis://redis:6379/0"
    
    # RabbitMQ
    RABBITMQ_URL: str = "amqp://jobhunter:jobhunter123@rabbitmq:5672/"
    
    # ElasticSearch
    ELASTICSEARCH_URL: str = "http://elasticsearch:9200"
    
    # MinIO
    MINIO_ENDPOINT: str = "minio:9000"
    MINIO_ACCESS_KEY: str
    MINIO_SECRET_KEY: str
    MINIO_SECURE: bool = False
    MINIO_BUCKET_NAME: str = "jobhunter"
    
    # Selenium
    SELENIUM_URL: str = "http://selenium-chrome:4444/wd/hub"
    HEADLESS: bool = True
    USER_AGENT: Optional[str] = None
    PAGE_LOAD_TIMEOUT: int = 30
    ELEMENT_WAIT_TIMEOUT: int = 20
    DYNAMIC_CONTENT_WAIT: int = 10
    CHROME_PROFILE_PATH: Optional[str] = None
    SAVE_SCREENSHOTS: bool = False
    SCREENSHOT_DIR: str = "screenshots"
    USE_PROXY: bool = False
    PROXY_URL: Optional[str] = None

    # External scraping credentials (optional)
    LINKEDIN_EMAIL: Optional[str] = None
    LINKEDIN_PASSWORD: Optional[str] = None
    MEDULLA_EMAIL: Optional[str] = None
    MEDULLA_PASSWORD: Optional[str] = None
    STARTUP_ISRAEL_EMAIL: Optional[str] = None
    STARTUP_ISRAEL_PASSWORD: Optional[str] = None
    ALLJOBS_COOKIES: Optional[str] = None
    DRUSHIM_COOKIES: Optional[str] = None
    JOBMASTER_COOKIES: Optional[str] = None
    COMEET_API_TOKEN: Optional[str] = None
    INDEED_SESSION_COOKIE: Optional[str] = None
    INDEED_PREFERRED_LOCALE: Optional[str] = None
    DEFAULT_SEARCH_LOCATION: str = "Israel"
    ADZUNA_APP_ID: Optional[str] = None
    ADZUNA_APP_KEY: Optional[str] = None
    ADZUNA_COUNTRY: str = "il"
    JOB_SEARCH_CONFIG_PATH: str = "backend/config/job_search.yaml"
    
    # Job Scraping
    SCRAPING_DELAY_MIN: int = 1
    SCRAPING_DELAY_MAX: int = 5
    SCRAPING_MAX_RETRIES: int = 3
    USER_AGENTS: List[str] = [
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
        "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36",
        "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36",
    ]
    SCRAPING_ENABLED_PLATFORMS: List[str] = [
        "linkedin",
        "alljobs",
        "drushim",
        "jobmaster",
        "comeet",
        "indeed",
        "medulla",
        "startup_israel",
        "adzuna",
    ]
    ALLJOBS_STEALTH_MODE: bool = False
    DRUSHIM_WAIT_FOR_SELECTOR: str = ".job-item"
    DRUSHIM_SCROLL_BEFORE_SCRAPE: bool = True
    JOBMASTER_USE_API: bool = True
    JOBMASTER_API_URL: str = "https://www.jobmaster.co.il/api/filterData"
    COMEET_USE_NEW_API: bool = True
    
    # AI Matching
    MATCH_THRESHOLD: int = 70
    SKILL_MATCH_WEIGHT: float = 0.4
    EXPERIENCE_MATCH_WEIGHT: float = 0.3
    LOCATION_MATCH_WEIGHT: float = 0.2
    JOB_TYPE_MATCH_WEIGHT: float = 0.1
    
    # NLP Models
    SPACY_MODEL: str = "en_core_web_sm"
    SPACY_MODEL_HEBREW: str = "he_core_news_sm"
    
    BACKEND_RELOAD: bool = True
    FRONTEND_DEV_SERVER: bool = True
    FRONTEND_DEV_SERVER_URL: str = "http://localhost:3000"
    
    class Config:
        env_file = ".env"
        case_sensitive = True


@lru_cache()
def get_settings() -> Settings:
    """Get cached settings instance"""
    return Settings()


settings = get_settings()

