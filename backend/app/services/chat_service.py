"""
AI Chat Service - Provides intelligent responses about jobs, resume, matching, etc.
"""
from typing import Optional, Dict, List
from sqlalchemy.orm import Session
from app.models.user import User
from app.models.resume import Resume
from app.models.job import Job, JobApplication
from app.services.job_matching import JobMatchingService
from app.core.logging import logger


class ChatService:
    """AI Chat Service for helping users with job hunting"""
    
    def __init__(self, db: Session, user: User):
        self.db = db
        self.user = user
        self.matching_service = JobMatchingService()
        
        # Greeting message
        self.greeting = (
            "שלום! אני עוזר AI של Personal Job Hunter. "
            "אני יכול לעזור עם שאלות על המשרות, הקורות חיים, התאמות, "
            "או כל דבר אחר הקשור לחיפוש עבודה. מה תרצה לדעת?"
        )
    
    async def process_message(self, message: str, context: Optional[Dict] = None) -> Dict:
        """Process user message and return intelligent response"""
        message_lower = message.lower().strip()
        
        # Handle empty or greeting messages
        if not message_lower or message_lower in ["שלום", "היי", "hi", "hello", "hey"]:
            return {
                "response": self.greeting,
                "suggestions": [
                    "איך להעלות קורות חיים?",
                    "מה המשרות המתאימות לי?",
                    "איך להשפר את הקורות חיים?",
                    "מה הסטטוס של הבקשות שלי?"
                ]
            }
        
        # Check for specific intents
        if any(word in message_lower for word in ["קורות חיים", "resume", "cv", "קו\"ח"]):
            return await self._handle_resume_questions(message_lower)
        
        if any(word in message_lower for word in ["משרות", "jobs", "משרה", "job"]):
            return await self._handle_job_questions(message_lower)
        
        if any(word in message_lower for word in ["התאמה", "match", "מותאם", "מתאים"]):
            return await self._handle_matching_questions(message_lower)
        
        if any(word in message_lower for word in ["בקשה", "application", "הגשתי", "סטטוס"]):
            return await self._handle_application_questions(message_lower)
        
        if any(word in message_lower for word in ["עזרה", "help", "איך", "help"]):
            return await self._handle_help_questions(message_lower)
        
        # Default response with context awareness
        return await self._handle_general_question(message_lower)
    
    async def _handle_resume_questions(self, message: str) -> Dict:
        """Handle questions about resume"""
        resume = self.db.query(Resume).filter(
            Resume.user_id == self.user.id,
            Resume.is_active == 1
        ).first()
        
        if not resume:
            return {
                "response": (
                    "לא מצאתי קורות חיים פעילים במערכת שלך. "
                    "אנא העלה קורות חיים דרך הדף 'קורות חיים' "
                    "כדי שאוכל לעזור לך למצוא משרות מתאימות."
                ),
                "suggestions": ["איך להעלות קורות חיים?"]
            }
        
        if any(word in message for word in ["איך", "how", "לשפר", "improve"]):
            skills_str = resume.skills or "[]"
            try:
                import json
                if isinstance(skills_str, str):
                    skills = json.loads(skills_str) if skills_str.startswith('[') else []
                else:
                    skills = skills_str if isinstance(skills_str, list) else []
            except:
                skills = []
            
            experience_years = resume.experience_years or 0
            
            suggestions = []
            if len(skills) < 5:
                suggestions.append("נסה להוסיף עוד מיומנויות טכניות רלוונטיות")
            if experience_years < 2:
                suggestions.append("הדגש פרויקטים אישיים וצדדים אישיים")
            
            response_text = f"קורות החיים שלך כוללים {len(skills)} מיומנויות ו-{experience_years} שנים ניסיון."
            if suggestions:
                response_text += " " + " ".join(suggestions[:2])
            else:
                response_text += " הקורות חיים שלך נראים טוב!"
            
            return {
                "response": response_text,
                "suggestions": suggestions
            }
        
        skills_str = resume.skills or "[]"
        try:
            import json
            if isinstance(skills_str, str):
                skills = json.loads(skills_str) if skills_str.startswith('[') else []
            else:
                skills = skills_str if isinstance(skills_str, list) else []
        except:
            skills = []
        
        return {
            "response": (
                f"יש לך קורות חיים פעילים במערכת עם {len(skills)} מיומנויות. "
                "מה תרצה לדעת עליהם?"
            ),
            "suggestions": [
                "איך לשפר את הקורות חיים?",
                "מה המשרות המתאימות לי?",
                "מה המיומנויות שלי?"
            ]
        }
    
    async def _handle_job_questions(self, message: str) -> Dict:
        """Handle questions about jobs"""
        jobs_count = self.db.query(Job).filter(Job.is_active == True).count()
        
        if jobs_count == 0:
            return {
                "response": (
                    "אין משרות במערכת כרגע. "
                    "נסה להפעיל Job Scraping דרך דף המשרות "
                    "כדי למצוא משרות חדשות."
                ),
                "suggestions": ["איך למצוא משרות?"]
            }
        
        if any(word in message for word in ["כמה", "how many", "מספר"]):
            return {
                "response": f"יש במערכת {jobs_count} משרות פעילות.",
                "suggestions": ["מה המשרות המתאימות לי?", "איך למצוא משרות?"]
            }
        
        if any(word in message for word in ["מתאים", "match", "התאמה"]):
            resume = self.db.query(Resume).filter(
                Resume.user_id == self.user.id,
                Resume.is_active == 1
            ).first()
            
            if not resume:
                return {
                    "response": "אנא העלה קורות חיים כדי לראות משרות מתאימות.",
                    "suggestions": ["איך להעלות קורות חיים?"]
                }
            
            matched_apps = self.db.query(JobApplication).filter(
                JobApplication.user_id == self.user.id
            ).count()
            
            return {
                "response": (
                    f"יש {jobs_count} משרות במערכת. "
                    f"הגשת {matched_apps} בקשות עד כה. "
                    "עבור למסך 'משרות' כדי לראות משרות מותאמות לקורות החיים שלך."
                ),
                "suggestions": [
                    "מה המשרות המתאימות לי?",
                    "מה הסטטוס של הבקשות שלי?"
                ]
            }
        
        return {
            "response": (
                f"יש במערכת {jobs_count} משרות פעילות. "
                "מה תרצה לדעת עליהן?"
            ),
            "suggestions": [
                "מה המשרות המתאימות לי?",
                "איך להפעיל חיפוש משרות?",
                "מה המשרות החדשות?"
            ]
        }
    
    async def _handle_matching_questions(self, message: str) -> Dict:
        """Handle questions about job matching"""
        resume = self.db.query(Resume).filter(
            Resume.user_id == self.user.id,
            Resume.is_active == 1
        ).first()
        
        if not resume:
            return {
                "response": "אנא העלה קורות חיים כדי שאוכל לחשב התאמות למשרות.",
                "suggestions": ["איך להעלות קורות חיים?"]
            }
        
        # Get matched jobs
        jobs = self.db.query(Job).filter(Job.is_active == True).all()
        matched_count = 0
        high_match_count = 0
        
        for job in jobs:
            score = self.matching_service.calculate_match_score(resume, job)
            if score >= 70:
                matched_count += 1
            if score >= 85:
                high_match_count += 1
        
        return {
            "response": (
                f"על סמך הקורות חיים שלך, יש {matched_count} משרות מתאימות (ציון 70+) "
                f"ו-{high_match_count} משרות עם התאמה גבוהה (ציון 85+). "
                "עבור למסך 'משרות' כדי לראות את כל המשרות המותאמות."
            ),
            "suggestions": [
                "מה המשרות המתאימות לי?",
                "איך לשפר את ההתאמה?",
                "מה המיומנויות הנדרשות?"
            ]
        }
    
    async def _handle_application_questions(self, message: str) -> Dict:
        """Handle questions about job applications"""
        applications = self.db.query(JobApplication).filter(
            JobApplication.user_id == self.user.id
        ).all()
        
        if not applications:
            return {
                "response": "עדיין לא הגשת בקשות למשרות. נסה למצוא משרות מתאימות ולהגיש בקשות.",
                "suggestions": [
                    "מה המשרות המתאימות לי?",
                    "איך למצוא משרות?"
                ]
            }
        
        statuses = {}
        for app in applications:
            status = app.status or "pending"
            statuses[status] = statuses.get(status, 0) + 1
        
        status_text = ", ".join([f"{count} ב-{status}" for status, count in statuses.items()])
        
        return {
            "response": (
                f"הגשת {len(applications)} בקשות למשרות. "
                f"הסטטוסים: {status_text}. "
                "עבור למסך 'בקשות' כדי לראות את כל הפרטים."
            ),
            "suggestions": [
                "מה הסטטוס של הבקשות שלי?",
                "איך להגיש בקשה חדשה?",
                "מה המשרות המתאימות לי?"
            ]
        }
    
    async def _handle_help_questions(self, message: str) -> Dict:
        """Handle help questions"""
        return {
            "response": (
                "אני יכול לעזור עם:\n"
                "• העלאת וניהול קורות חיים\n"
                "• חיפוש ומציאת משרות\n"
                "• חישוב התאמות בין קורות חיים למשרות\n"
                "• מעקב אחר בקשות למשרות\n"
                "• עצות לשיפור קורות חיים\n\n"
                "מה תרצה לדעת?"
            ),
            "suggestions": [
                "איך להעלות קורות חיים?",
                "איך למצוא משרות?",
                "מה המשרות המתאימות לי?",
                "איך לשפר את הקורות חיים?"
            ]
        }
    
    async def _handle_general_question(self, message: str) -> Dict:
        """Handle general questions"""
        # Get user context
        resume = self.db.query(Resume).filter(
            Resume.user_id == self.user.id,
            Resume.is_active == 1
        ).first()
        
        applications_count = self.db.query(JobApplication).filter(
            JobApplication.user_id == self.user.id
        ).count()
        
        context_info = ""
        if resume:
            context_info = f"יש לך קורות חיים פעילים במערכת. "
        if applications_count > 0:
            context_info += f"הגשת {applications_count} בקשות למשרות. "
        
        return {
            "response": (
                f"{context_info}"
                "אני יכול לעזור עם שאלות על משרות, קורות חיים, התאמות ובקשות. "
                "מה תרצה לדעת? נסה לשאול שאלה ספציפית יותר."
            ),
            "suggestions": [
                "מה המשרות המתאימות לי?",
                "איך לשפר את הקורות חיים?",
                "מה הסטטוס של הבקשות שלי?",
                "איך למצוא משרות?"
            ]
        }

