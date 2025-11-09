"""
Semantic job matching using embeddings
"""
from typing import List, Dict, Optional
import numpy as np
from sklearn.metrics.pairwise import cosine_similarity
from app.models.resume import Resume
from app.models.job import Job
from app.core.logging import logger
import json

try:
    from sentence_transformers import SentenceTransformer
    SENTENCE_TRANSFORMERS_AVAILABLE = True
except ImportError:
    SENTENCE_TRANSFORMERS_AVAILABLE = False
    SentenceTransformer = None

# Global model instance
_embedding_model = None


def get_embedding_model():
    """Get or create embedding model"""
    global _embedding_model
    if _embedding_model is None and SENTENCE_TRANSFORMERS_AVAILABLE:
        try:
            # Use a multilingual model that supports Hebrew and English
            _embedding_model = SentenceTransformer('paraphrase-multilingual-MiniLM-L12-v2')
            logger.info("Loaded semantic embedding model")
        except Exception as e:
            logger.error(f"Error loading embedding model: {e}")
            _embedding_model = None
    return _embedding_model


class SemanticMatchingService:
    """Semantic job matching using sentence transformers"""
    
    def __init__(self):
        self.model = get_embedding_model()
        self.use_semantic = self.model is not None
    
    def calculate_semantic_match_score(
        self, 
        resume: Resume, 
        job: Job,
        include_style_analysis: bool = True
    ) -> Dict[str, float]:
        """
        Calculate semantic match score with style analysis
        
        Returns:
            Dict with scores for different aspects:
            - semantic_score: Overall semantic similarity
            - style_score: Startup vs Enterprise match
            - seniority_score: Seniority level match
            - overall_score: Combined score
        """
        try:
            # Build resume and job text representations
            resume_text = self._build_resume_text(resume)
            job_text = self._build_job_text(job)

            if self.use_semantic:
                semantic_score = self._calculate_semantic_similarity(resume_text, job_text)
            else:
                logger.warning("Embedding model not available, using keyword overlap for semantic score")
                semantic_score = self._calculate_keyword_overlap(resume_text, job_text)

            # Style analysis (Startup vs Enterprise)
            style_score = 0.5
            if include_style_analysis:
                style_score = self._analyze_company_style(resume_text, job_text)

            # Seniority level analysis
            seniority_score = self._analyze_seniority_level(resume_text, job_text)

            # Combined score (weighted)
            overall_score = (
                semantic_score * 0.5 +
                style_score * 0.2 +
                seniority_score * 0.3
            )

            return {
                "semantic_score": float(semantic_score),
                "style_score": float(style_score),
                "seniority_score": float(seniority_score),
                "overall_score": float(overall_score)
            }

        except Exception as e:
            logger.error(f"Error in semantic matching: {e}")
            return {
                "semantic_score": 0.4,
                "style_score": 0.4,
                "seniority_score": 0.4,
                "overall_score": 0.4
            }
    
    def _build_resume_text(self, resume: Resume) -> str:
        """Build comprehensive resume text for embedding"""
        parts = []
        
        # Skills
        if resume.skills:
            skills_str = resume.skills
            if isinstance(skills_str, str):
                try:
                    skills = json.loads(skills_str) if skills_str.startswith('[') else []
                except:
                    skills = []
            else:
                skills = skills_str if isinstance(skills_str, list) else []
            
            if skills:
                parts.append(f"Skills: {', '.join(skills)}")
        
        # Experience
        if resume.experience:
            exp_str = resume.experience
            if isinstance(exp_str, str):
                try:
                    experience = json.loads(exp_str) if exp_str.startswith('[') else []
                except:
                    experience = []
            else:
                experience = exp_str if isinstance(exp_str, list) else []
            
            if experience:
                exp_text = " ".join([
                    f"{exp.get('title', '')} at {exp.get('company', '')} "
                    f"({exp.get('duration', '')})" 
                    for exp in experience if isinstance(exp, dict)
                ])
                parts.append(f"Experience: {exp_text}")
        
        # Raw text
        if resume.raw_text:
            parts.append(resume.raw_text[:1000])  # Limit length
        
        return " ".join(parts)
    
    def _build_job_text(self, job: Job) -> str:
        """Build comprehensive job text for embedding"""
        parts = []
        
        if job.title:
            parts.append(f"Job Title: {job.title}")
        
        if job.company:
            parts.append(f"Company: {job.company}")
        
        if job.description:
            parts.append(job.description[:1000])  # Limit length
        
        if job.requirements:
            parts.append(f"Requirements: {job.requirements[:500]}")
        
        if job.required_skills:
            skills = job.required_skills
            if isinstance(skills, list):
                parts.append(f"Required Skills: {', '.join(skills)}")
        
        return " ".join(parts)
    
    def _calculate_semantic_similarity(self, text1: str, text2: str) -> float:
        """Calculate semantic similarity using embeddings"""
        if not text1 or not text2:
            return 0.0
        
        try:
            # Generate embeddings
            embeddings = self.model.encode([text1, text2])
            
            # Calculate cosine similarity
            similarity = cosine_similarity([embeddings[0]], [embeddings[1]])[0][0]
            
            return float(similarity)
        
        except Exception as e:
            logger.error(f"Error calculating semantic similarity: {e}")
            return 0.0

    def _calculate_keyword_overlap(self, text1: str, text2: str) -> float:
        """Fallback similarity using keyword overlap (Jaccard)."""
        if not text1 or not text2:
            return 0.0

        tokens1 = self._tokenize(text1)
        tokens2 = self._tokenize(text2)

        if not tokens1 or not tokens2:
            return 0.0

        intersection = len(tokens1 & tokens2)
        union = len(tokens1 | tokens2)
        if union == 0:
            return 0.0
        score = intersection / union
        return float(min(1.0, score * 3))  # boost overlap for better ranking
    
    def _analyze_company_style(self, resume_text: str, job_text: str) -> float:
        """Analyze if resume matches company style (Startup vs Enterprise)"""
        # Startup keywords
        startup_keywords = [
            "startup", "fast-paced", "agile", "scrappy", "early-stage",
            "innovative", "disruptive", "flexible", "autonomous", "wear many hats"
        ]
        
        # Enterprise keywords
        enterprise_keywords = [
            "enterprise", "large-scale", "established", "corporate",
            "structured", "process-driven", "enterprise-grade", "mature",
            "best practices", "compliance", "governance"
        ]
        
        resume_lower = resume_text.lower()
        job_lower = job_text.lower()
        
        # Count keywords
        resume_startup = sum(1 for kw in startup_keywords if kw in resume_lower)
        resume_enterprise = sum(1 for kw in enterprise_keywords if kw in resume_lower)
        
        job_startup = sum(1 for kw in startup_keywords if kw in job_lower)
        job_enterprise = sum(1 for kw in enterprise_keywords if kw in job_lower)
        
        # Determine style
        resume_style = "startup" if resume_startup > resume_enterprise else "enterprise"
        job_style = "startup" if job_startup > job_enterprise else "enterprise"
        
        # Score based on match
        if resume_style == job_style:
            return 1.0
        elif (resume_startup == 0 and resume_enterprise == 0) or (job_startup == 0 and job_enterprise == 0):
            return 0.7  # Neutral if no clear style
        else:
            return 0.4  # Mismatch
    
    def _analyze_seniority_level(self, resume_text: str, job_text: str) -> float:
        """Analyze seniority level match"""
        # Senior keywords
        senior_keywords = [
            "senior", "lead", "principal", "architect", "manager", "director",
            "expert", "seasoned", "5+ years", "10+ years", "extensive experience"
        ]
        
        # Junior keywords
        junior_keywords = [
            "junior", "entry", "graduate", "intern", "associate", "0-2 years",
            "fresh", "new graduate", "entry-level"
        ]
        
        # Mid-level keywords
        mid_keywords = [
            "mid-level", "intermediate", "3-5 years", "mid-senior"
        ]
        
        resume_lower = resume_text.lower()
        job_lower = job_text.lower()
        
        # Count keywords
        resume_senior = sum(1 for kw in senior_keywords if kw in resume_lower)
        resume_junior = sum(1 for kw in junior_keywords if kw in resume_lower)
        resume_mid = sum(1 for kw in mid_keywords if kw in resume_lower)
        
        job_senior = sum(1 for kw in senior_keywords if kw in job_lower)
        job_junior = sum(1 for kw in junior_keywords if kw in job_lower)
        job_mid = sum(1 for kw in mid_keywords if kw in job_lower)
        
        # Determine level
        def get_level(senior, mid, junior):
            if senior > mid and senior > junior:
                return "senior"
            elif junior > mid and junior > senior:
                return "junior"
            elif mid > 0:
                return "mid"
            else:
                return "unknown"
        
        resume_level = get_level(resume_senior, resume_mid, resume_junior)
        job_level = get_level(job_senior, job_mid, job_junior)
        
        # Score based on match
        if resume_level == job_level:
            return 1.0
        elif resume_level == "unknown" or job_level == "unknown":
            return 0.7  # Neutral if unclear
        elif (resume_level == "senior" and job_level == "mid") or (resume_level == "mid" and job_level == "junior"):
            return 0.8  # Overqualified is usually OK
        elif (resume_level == "junior" and job_level == "senior") or (resume_level == "mid" and job_level == "senior"):
            return 0.3  # Underqualified
        else:
            return 0.5  # Partial match

    @staticmethod
    def _tokenize(text: str) -> set:
        tokens = {token.lower() for token in text.split() if len(token) > 2}
        return tokens

