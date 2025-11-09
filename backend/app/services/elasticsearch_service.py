"""
ElasticSearch service for job indexing and search
"""
from typing import List, Dict
from elasticsearch import Elasticsearch
from app.core.config import settings
from app.models.job import Job
from loguru import logger


class ElasticsearchService:
    """ElasticSearch service for job search"""
    
    def __init__(self):
        try:
            self.client = Elasticsearch([settings.ELASTICSEARCH_URL])
            self.index_name = "jobs"
            self._ensure_index_exists()
        except Exception as e:
            logger.warning(f"Could not initialize ElasticSearch client: {e}")
            self.client = None
            self.index_name = "jobs"
    
    def _ensure_index_exists(self):
        """Create index if it doesn't exist"""
        try:
            if not self.client.indices.exists(index=self.index_name):
                mapping = {
                    "mappings": {
                        "properties": {
                            "title": {"type": "text", "analyzer": "standard"},
                            "company": {"type": "text", "analyzer": "standard"},
                            "location": {"type": "text", "analyzer": "standard"},
                            "description": {"type": "text", "analyzer": "standard"},
                            "requirements": {"type": "text", "analyzer": "standard"},
                            "job_type": {"type": "keyword"},
                            "source": {"type": "keyword"},
                            "posted_date": {"type": "date"},
                            "required_skills": {"type": "keyword"},
                        }
                    }
                }
                # Elasticsearch 8.x uses different API
                try:
                    self.client.indices.create(index=self.index_name, body=mapping)
                except TypeError:
                    # New API format
                    self.client.indices.create(index=self.index_name, mappings=mapping["mappings"])
                logger.info(f"Created ElasticSearch index: {self.index_name}")
        except Exception as e:
            logger.warning(f"Could not ensure ElasticSearch index exists: {e}")
    
    def index_job(self, job: Job):
        """Index a job in ElasticSearch"""
        if not self.client:
            return
        
        try:
            doc = {
                "id": job.id,
                "title": job.title,
                "company": job.company,
                "location": job.location,
                "description": job.description,
                "requirements": job.requirements,
                "job_type": job.job_type,
                "source": job.source,
                "posted_date": job.posted_date.isoformat() if job.posted_date else None,
                "required_skills": job.required_skills or [],
            }
            
            # Elasticsearch 8.x uses different API
            try:
                self.client.index(index=self.index_name, id=job.id, document=doc)
            except TypeError:
                # Fallback to old API
                self.client.index(index=self.index_name, id=job.id, body=doc)
            logger.debug(f"Indexed job {job.id} in ElasticSearch")
        
        except Exception as e:
            logger.error(f"Error indexing job in ElasticSearch: {e}")
    
    def search_jobs(self, query: str, filters: Dict = None, size: int = 20) -> List[Dict]:
        """Search jobs in ElasticSearch"""
        if not self.client:
            return []
        
        try:
            search_body = {
                "query": {
                    "multi_match": {
                        "query": query,
                        "fields": ["title^2", "description", "company", "requirements"],
                        "type": "best_fields"
                    }
                },
                "size": size
            }
            
            if filters:
                # Add filters
                pass
            
            # Elasticsearch 8.x uses different API
            try:
                response = self.client.search(index=self.index_name, body=search_body)
            except TypeError:
                # New API format
                response = self.client.search(index=self.index_name, **search_body)
            return [hit["_source"] for hit in response["hits"]["hits"]]
        
        except Exception as e:
            logger.error(f"Error searching jobs in ElasticSearch: {e}")
            return []
    
    def delete_job(self, job_id: int):
        """Delete a job from ElasticSearch"""
        if not self.client:
            return
        
        try:
            self.client.delete(index=self.index_name, id=job_id)
        except Exception as e:
            logger.error(f"Error deleting job from ElasticSearch: {e}")

