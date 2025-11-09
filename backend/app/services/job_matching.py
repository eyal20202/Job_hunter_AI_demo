"""
AI-powered job matching service
"""
from typing import List, Dict
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
import numpy as np
from app.core.config import settings
from app.models.resume import Resume
from app.models.job import Job
from app.services.semantic_matching import SemanticMatchingService
from loguru import logger


class JobMatchingService:
    """Job matching service using AI/NLP"""
    
    def __init__(self):
        self.skill_weight = settings.SKILL_MATCH_WEIGHT
        self.experience_weight = settings.EXPERIENCE_MATCH_WEIGHT
        self.location_weight = settings.LOCATION_MATCH_WEIGHT
        self.job_type_weight = settings.JOB_TYPE_MATCH_WEIGHT
        self.semantic_service = SemanticMatchingService()
    
    def calculate_match_score(self, resume: Resume, job: Job) -> float:
        """Calculate match score between resume and job"""
        try:
            # Skill matching
            skill_score = self._calculate_skill_match(resume.skills or [], job.required_skills or [])
            
            # Experience matching
            experience_score = self._calculate_experience_match(resume.experience or [], job.requirements or "")
            
            # Location matching
            location_score = self._calculate_location_match(
                resume.user.preferred_location if resume.user else None,
                job.location
            )
            
            # Job type matching
            job_type_score = self._calculate_job_type_match(
                resume.user.preferred_job_type if resume.user else None,
                job.job_type
            )
            
            # Text similarity (description + requirements)
            text_score = self._calculate_text_similarity(
                resume.raw_text or "",
                f"{job.description or ''} {job.requirements or ''}"
            )
            
            # Semantic matching (if available)
            semantic_scores = self.semantic_service.calculate_semantic_match_score(resume, job)
            semantic_score = semantic_scores.get("overall_score", 0.5)
            
            # Weighted combination
            # Use semantic score if available, otherwise use text similarity
            if self.semantic_service.use_semantic:
                total_score = (
                    skill_score * self.skill_weight +
                    experience_score * self.experience_weight +
                    location_score * self.location_weight +
                    job_type_score * self.job_type_weight +
                    semantic_score * 0.4  # Higher weight for semantic matching
                )
            else:
                total_score = (
                    skill_score * self.skill_weight +
                    experience_score * self.experience_weight +
                    location_score * self.location_weight +
                    job_type_score * self.job_type_weight +
                    text_score * 0.3  # Text similarity weight
                )
            
            # Ensure score is between 0 and 100
            final_score = round(total_score * 100, 2)
            return min(100.0, max(0.0, final_score))  # Clamp between 0 and 100
        
        except Exception as e:
            logger.error(f"Error calculating match score: {e}")
            return 0.0
    
    def _calculate_skill_match(self, resume_skills: List[str], job_skills: List[str]) -> float:
        """Calculate skill matching score"""
        if not resume_skills or not job_skills:
            return 0.0
        
        # Normalize skills to lowercase
        resume_skills_lower = [s.lower() for s in resume_skills]
        job_skills_lower = [s.lower() for s in job_skills]
        
        # Calculate intersection
        matching_skills = set(resume_skills_lower) & set(job_skills_lower)
        
        if not job_skills_lower:
            return 0.0
        
        # Score = matching skills / required skills
        score = len(matching_skills) / len(job_skills_lower)
        return min(score, 1.0)  # Cap at 1.0
    
    def _calculate_experience_match(self, resume_experience: List[Dict], job_requirements: str) -> float:
        """Calculate experience matching score"""
        if not resume_experience or not job_requirements:
            return 0.5  # Neutral score if data is missing
        
        # Extract experience-related keywords from job requirements
        exp_keywords = ["years", "experience", "senior", "junior", "entry", "level"]
        job_lower = job_requirements.lower()
        
        has_exp_requirement = any(keyword in job_lower for keyword in exp_keywords)
        
        if not has_exp_requirement:
            return 0.8  # If no specific experience requirement, give high score
        
        # Simple heuristic: if resume has experience, give good score
        if len(resume_experience) > 0:
            return 0.7
        
        return 0.3
    
    def _calculate_location_match(self, preferred_location: str, job_location: str) -> float:
        """Calculate location matching score"""
        if not preferred_location or not job_location:
            return 0.5  # Neutral if no preference
        
        preferred_lower = preferred_location.lower()
        job_lower = job_location.lower()
        
        # Exact match
        if preferred_lower in job_lower or job_lower in preferred_lower:
            return 1.0
        
        # Partial match (e.g., "Tel Aviv" in "Tel Aviv, Israel")
        if any(word in job_lower for word in preferred_lower.split() if len(word) > 2):
            return 0.8
        
        # Remote work
        if "remote" in job_lower or "hybrid" in job_lower:
            return 0.9
        
        return 0.3  # Low score for mismatch
    
    def _calculate_job_type_match(self, preferred_job_type: str, job_type: str) -> float:
        """Calculate job type matching score"""
        if not preferred_job_type or not job_type:
            return 0.5  # Neutral if no preference
        
        if preferred_job_type.lower() == job_type.lower():
            return 1.0
        
        return 0.3  # Mismatch
    
    def _calculate_text_similarity(self, resume_text: str, job_text: str) -> float:
        """Calculate text similarity using TF-IDF and cosine similarity"""
        if not resume_text or not job_text:
            return 0.0
        
        try:
            # Use TF-IDF vectorization
            vectorizer = TfidfVectorizer(max_features=100, stop_words='english')
            texts = [resume_text, job_text]
            
            tfidf_matrix = vectorizer.fit_transform(texts)
            similarity = cosine_similarity(tfidf_matrix[0:1], tfidf_matrix[1:2])[0][0]
            
            return float(similarity)
        
        except Exception as e:
            logger.error(f"Error calculating text similarity: {e}")
            return 0.0

