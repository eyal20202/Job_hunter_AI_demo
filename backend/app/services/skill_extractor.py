"""
Skill extraction service for job descriptions
"""
import re
from typing import List, Set
from app.core.config import settings
from loguru import logger

# Common technical skills keywords
TECH_SKILLS = {
    # Programming Languages
    "python", "java", "javascript", "typescript", "c++", "c#", "c", "php", "ruby", "go", "rust", "swift", "kotlin",
    "scala", "r", "matlab", "perl", "shell", "bash", "powershell",
    
    # Web Technologies
    "html", "css", "react", "vue", "angular", "node.js", "express", "django", "flask", "fastapi", "spring",
    "rails", "laravel", "symfony", "next.js", "nuxt.js", "svelte", "jquery", "bootstrap", "tailwind",
    
    # Databases
    "sql", "postgresql", "mysql", "mongodb", "redis", "elasticsearch", "cassandra", "oracle", "sqlite",
    "dynamodb", "couchdb", "neo4j",
    
    # Cloud & DevOps
    "aws", "azure", "gcp", "docker", "kubernetes", "terraform", "ansible", "jenkins", "gitlab", "github",
    "ci/cd", "devops", "microservices", "serverless", "lambda",
    
    # Machine Learning & Data Science
    "machine learning", "deep learning", "ai", "nlp", "computer vision", "tensorflow", "pytorch", "keras",
    "scikit-learn", "pandas", "numpy", "matplotlib", "seaborn", "jupyter", "data science", "big data",
    "hadoop", "spark", "kafka",
    
    # Mobile
    "android", "ios", "react native", "flutter", "xamarin", "ionic",
    
    # Tools & Others
    "git", "linux", "unix", "agile", "scrum", "jira", "confluence", "slack", "rest api", "graphql",
    "microservices", "api", "rest", "soap", "oauth", "jwt", "oauth2",
}

# Soft skills keywords
SOFT_SKILLS = {
    "leadership", "communication", "teamwork", "problem solving", "analytical", "creative", "adaptability",
    "time management", "project management", "collaboration", "presentation", "negotiation", "mentoring",
}


class SkillExtractor:
    """Extract skills from job descriptions"""
    
    def __init__(self):
        self.tech_skills = TECH_SKILLS
        self.soft_skills = SOFT_SKILLS
    
    def extract_skills_from_text(self, text: str) -> List[str]:
        """Extract skills from text"""
        if not text:
            return []
        
        text_lower = text.lower()
        found_skills = set()
        
        # Extract tech skills
        for skill in self.tech_skills:
            # Match whole words
            pattern = r'\b' + re.escape(skill) + r'\b'
            if re.search(pattern, text_lower, re.IGNORECASE):
                found_skills.add(skill.title())
        
        # Extract soft skills
        for skill in self.soft_skills:
            pattern = r'\b' + re.escape(skill) + r'\b'
            if re.search(pattern, text_lower, re.IGNORECASE):
                found_skills.add(skill.title())
        
        # Extract skills from common patterns
        # Pattern: "X years of experience with Y"
        experience_pattern = r'experience\s+with\s+([a-zA-Z\s+]+?)(?:\s|,|\.|;|$)'
        matches = re.findall(experience_pattern, text_lower)
        for match in matches:
            skills_in_match = self._extract_skills_from_phrase(match)
            found_skills.update(skills_in_match)
        
        # Pattern: "Proficient in X, Y, Z"
        proficient_pattern = r'(?:proficient|skilled|experienced|knowledge)\s+(?:in|with)\s+([a-zA-Z\s,]+?)(?:\s|\.|;|$)'
        matches = re.findall(proficient_pattern, text_lower)
        for match in matches:
            # Split by comma and extract skills
            skills_list = [s.strip() for s in match.split(',')]
            for skill_phrase in skills_list:
                skills_in_phrase = self._extract_skills_from_phrase(skill_phrase)
                found_skills.update(skills_in_phrase)
        
        return sorted(list(found_skills))
    
    def _extract_skills_from_phrase(self, phrase: str) -> List[str]:
        """Extract skills from a phrase"""
        phrase_lower = phrase.lower().strip()
        found = []
        
        for skill in self.tech_skills:
            if skill in phrase_lower:
                found.append(skill.title())
        
        return found
    
    def extract_experience_requirements(self, text: str) -> dict:
        """Extract experience requirements from text"""
        if not text:
            return {}
        
        text_lower = text.lower()
        requirements = {}
        
        # Extract years of experience
        years_pattern = r'(\d+)\+?\s*(?:years?|yrs?)\s+(?:of\s+)?(?:experience|exp)'
        years_match = re.search(years_pattern, text_lower)
        if years_match:
            requirements['min_years'] = int(years_match.group(1))
        
        # Extract experience level
        if re.search(r'\b(senior|sr\.?|lead|principal|architect)\b', text_lower):
            requirements['level'] = 'senior'
        elif re.search(r'\b(junior|jr\.?|entry|graduate|intern)\b', text_lower):
            requirements['level'] = 'junior'
        elif re.search(r'\b(mid|middle|intermediate)\b', text_lower):
            requirements['level'] = 'mid'
        else:
            requirements['level'] = 'any'
        
        return requirements

