"""
Resume parsing service using NLP
"""
import re
import io
from collections import Counter
from datetime import datetime
from typing import Dict, List, Any, Optional, Tuple

from dateutil import parser as date_parser
from dateutil.relativedelta import relativedelta
from fastapi import UploadFile
import pdfplumber
from docx import Document
import spacy
from app.core.config import settings
from loguru import logger

# Load spaCy models (lazy loading)
_nlp_en = None
_nlp_he = None


def get_nlp_model(lang: str = "en"):
    """Get spaCy model (lazy loading) - returns None if not available"""
    global _nlp_en, _nlp_he
    
    if lang == "en":
        if _nlp_en is None:
            try:
                _nlp_en = spacy.load(settings.SPACY_MODEL)
            except (OSError, IOError):
                try:
                    _nlp_en = spacy.load("en_core_web_sm")  # Fallback
                except (OSError, IOError):
                    logger.warning(f"spaCy model not available. NLP features will be limited. Install with: python -m spacy download {settings.SPACY_MODEL}")
                    _nlp_en = None
        return _nlp_en
    else:
        if _nlp_he is None:
            try:
                _nlp_he = spacy.load(settings.SPACY_MODEL_HEBREW)
            except (OSError, IOError):
                logger.warning(f"Hebrew spaCy model not available. NLP features will be limited.")
                _nlp_he = None
        return _nlp_he


TECH_KEYWORDS_EN = [
    "python", "javascript", "typescript", "java", "c#", "c++", "c", "go", "golang",
    "ruby", "php", "swift", "kotlin", "rust", "scala", "react", "react.js", "reactjs",
    "angular", "vue", "vue.js", "node", "node.js", "express", "django", "flask",
    "fastapi", "spring", "spring boot", "laravel", "symfony", "rails", "postgresql",
    "mysql", "mongodb", "redis", "elasticsearch", "kafka", "rabbitmq", "docker",
    "kubernetes", "aws", "azure", "gcp", "terraform", "ansible", "linux", "git",
    "ci/cd", "jenkins", "github actions", "ml", "ai", "machine learning",
    "deep learning", "nlp", "pytorch", "tensorflow", "pandas", "spark", "hadoop",
]

TECH_KEYWORDS_HE = [
    "פייתון", "ג'אווהסקריפט", "טייפסקריפט", "ג'אווה", "ראסט", "קוברנטיס", "דוקר",
    "ענן", "AWS", "אז'ור", "גוגל קלאוד", "בדיקות", "אוטומציה", "מסדי נתונים",
    "פוסטגרס", "ריוקט", "אנגולר", "וויו", "מייקרוסופט", "מכונה", "בינה מלאכותית",
    "למידת מכונה", "ניתוח נתונים", "DevOps", "סייבר", "Full Stack", "מיקרו שירותים",
]


class ResumeParserService:
    """Resume parsing service"""
    
    def __init__(self):
        self.nlp = get_nlp_model("en")
    
    async def parse_resume(self, file: UploadFile, file_path: str) -> Dict[str, Any]:
        """Parse a resume file and extract structured data"""
        try:
            # Read file content
            file_content = await file.read()
            
            # Extract text based on file type
            if file.content_type == "application/pdf":
                text = self._extract_text_from_pdf(file_content)
            elif file.content_type == "application/vnd.openxmlformats-officedocument.wordprocessingml.document":
                text = self._extract_text_from_docx(file_content)
            else:
                raise ValueError(f"Unsupported file type: {file.content_type}")
            
            # Parse structured data
            parsed_data = self._parse_text(text)
            parsed_data["raw_text"] = text
            
            return parsed_data
        
        except Exception as e:
            logger.error(f"Error parsing resume: {e}")
            raise
    
    def _extract_text_from_pdf(self, file_content: bytes) -> str:
        """Extract text from PDF"""
        try:
            with pdfplumber.open(io.BytesIO(file_content)) as pdf:
                text = "\n".join([page.extract_text() or "" for page in pdf.pages])
            return text
        except Exception as e:
            logger.error(f"Error extracting text from PDF: {e}")
            raise
    
    def _extract_text_from_docx(self, file_content: bytes) -> str:
        """Extract text from DOCX"""
        try:
            doc = Document(io.BytesIO(file_content))
            text = "\n".join([para.text for para in doc.paragraphs])
            return text
        except Exception as e:
            logger.error(f"Error extracting text from DOCX: {e}")
            raise
    
    def _parse_text(self, text: str) -> Dict[str, Any]:
        """Parse text and extract structured data"""
        # Extract email
        email = self._extract_email(text)
        
        # Extract phone
        phone = self._extract_phone(text)
        
        # Extract name (first line usually)
        name = self._extract_name(text)
        
        # Extract skills using NLP
        skills = self._extract_skills(text)
        
        # Extract experience
        experience = self._extract_experience(text)
        
        # Extract education
        education = self._extract_education(text)
        
        # Extract languages
        languages = self._extract_languages(text)
        
        return {
            "name": name,
            "email": email,
            "phone": phone,
            "skills": skills,
            "experience": experience,
            "education": education,
            "languages": languages,
        }
    
    def _extract_email(self, text: str) -> Optional[str]:
        """Extract email address"""
        email_pattern = r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b'
        match = re.search(email_pattern, text)
        return match.group(0) if match else None
    
    def _extract_phone(self, text: str) -> Optional[str]:
        """Extract phone number"""
        phone_patterns = [
            r'\+?972-?\d{1,2}-?\d{3}-?\d{4}',  # Israeli format
            r'\+?\d{1,3}[-.\s]?\(?\d{3}\)?[-.\s]?\d{3}[-.\s]?\d{4}',  # General format
        ]
        for pattern in phone_patterns:
            match = re.search(pattern, text)
            if match:
                return match.group(0)
        return None
    
    def _extract_name(self, text: str) -> Optional[str]:
        """Extract name from resume (usually first line)"""
        lines = text.split("\n")
        for line in lines[:5]:  # Check first 5 lines
            line = line.strip()
            if line and len(line) < 50:  # Name is usually short
                # Use NLP to check if it's likely a name (if available)
                if self.nlp:
                    try:
                        doc = self.nlp(line)
                        if any(token.ent_type_ == "PERSON" for token in doc):
                            return line
                    except:
                        pass
                # Fallback: return first non-empty short line
                if line and not any(char.isdigit() for char in line[:5]):  # Probably not a date
                    return line
        return lines[0].strip() if lines else None
    
    def _extract_skills(self, text: str) -> List[str]:
        """Extract skills using NLP and keyword matching"""
        skills = []
        
        text_lower = text.lower()
        for keyword in TECH_KEYWORDS_EN:
            if keyword in text_lower:
                skills.append(keyword.title())

        for keyword in TECH_KEYWORDS_HE:
            if keyword in text_lower:
                skills.append(keyword)
        
        # Use NLP to extract skills from sentences (if available)
        if self.nlp:
            try:
                doc = self.nlp(text)
                for token in doc:
                    if token.pos_ in ["NOUN", "PROPN"] and len(token.text) > 3:
                        # Check if it's a technical term
                        if any(char.isupper() for char in token.text) or token.text.lower() in TECH_KEYWORDS_EN:
                            if token.text not in skills:
                                skills.append(token.text)
            except Exception as e:
                logger.warning(f"Error using NLP for skill extraction: {e}")
        
        unique_skills = sorted({skill.strip(): None for skill in skills}.keys(), key=str.lower)
        return unique_skills  # Remove duplicates while keeping deterministic order
    
    def _extract_experience(self, text: str) -> List[Dict[str, Any]]:
        """Extract work experience"""
        experience = []
        
        exp_sections = ["experience", "work experience", "professional experience", "employment history", "career"]
        stop_sections = ["education", "skills", "projects", "certifications", "summary"]

        lines = [line.strip().strip("-•·") for line in text.split("\n")]
        lines = [line for line in lines if line]

        collecting = False
        current_entry: List[str] = []
        entries: List[List[str]] = []

        for line in lines:
            line_lower = line.lower()
            if any(section in line_lower for section in exp_sections):
                collecting = True
                if current_entry:
                    entries.append(current_entry)
                    current_entry = []
                continue

            if collecting and any(section in line_lower for section in stop_sections):
                if current_entry:
                    entries.append(current_entry)
                break

            if not collecting:
                continue

            if self._looks_like_new_experience_entry(line) and current_entry:
                entries.append(current_entry)
                current_entry = []

            current_entry.append(line)

        if current_entry:
            entries.append(current_entry)

        parsed_entries = [
            entry for entry in (self._parse_experience_entry(item) for item in entries)
            if entry
        ]

        return parsed_entries
    
    def _extract_education(self, text: str) -> List[Dict[str, Any]]:
        """Extract education information"""
        education = []
        
        # Look for education section
        edu_keywords = ["education", "university", "degree", "bachelor", "master", "phd"]
        lines = text.split("\n")
        
        in_education_section = False
        
        for line in lines:
            line_lower = line.lower()
            if any(keyword in line_lower for keyword in edu_keywords):
                in_education_section = True
                continue
            
            if in_education_section:
                if len(line.strip()) > 5:
                    education.append({"description": line.strip()})
        
        return education
    
    def _extract_languages(self, text: str) -> List[str]:
        """Extract languages"""
        languages = []
        
        lang_keywords = ["english", "hebrew", "arabic", "spanish", "french", "german"]
        text_lower = text.lower()
        
        for lang in lang_keywords:
            if lang in text_lower:
                languages.append(lang.title())
        
        return languages

    def _looks_like_new_experience_entry(self, line: str) -> bool:
        """Heuristics to determine if a line starts a new experience entry."""
        if re.search(r'\b(19|20)\d{2}\b', line):
            return True
        if re.search(r'(Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Sept|Oct|Nov|Dec)[a-z]*\s+\d{4}', line, re.IGNORECASE):
            return True
        if re.search(r'\bPresent\b|\bCurrent\b', line, re.IGNORECASE):
            return True
        if " at " in line.lower() or " @ " in line or " - " in line:
            return True
        if line.isupper() and len(line.split()) <= 6:
            return True
        return False

    def _parse_experience_entry(self, lines: List[str]) -> Optional[Dict[str, Any]]:
        """Parse a block of lines representing a single experience entry."""
        if not lines:
            return None

        header = lines[0]
        additional_lines = lines[1:]
        summary = " ".join(additional_lines).strip() or None
        full_text = " ".join(lines)

        title, company = self._extract_title_and_company(header)
        start_date, end_date = self._extract_dates(full_text)
        duration_months, duration_human = self._calculate_duration(start_date, end_date)
        technologies = self._extract_technologies(full_text)

        if not title and summary:
            title = header

        return {
            "title": title,
            "company": company,
            "summary": summary,
            "start_date": start_date.isoformat() if start_date else None,
            "end_date": end_date.isoformat() if end_date else None,
            "is_current": end_date is None,
            "duration_months": duration_months,
            "duration_human": duration_human,
            "technologies": technologies,
            "raw_entry": full_text,
        }

    def _extract_title_and_company(self, header: str) -> Tuple[Optional[str], Optional[str]]:
        """Extract role title and company name from the header line."""
        header_clean = header.replace("•", "").strip(" -–—")

        patterns = [
            r"^(?P<title>.+?)\s+at\s+(?P<company>.+)$",
            r"^(?P<title>.+?)\s+@\s+(?P<company>.+)$",
            r"^(?P<company>.+?)\s+-\s+(?P<title>.+)$",
            r"^(?P<title>.+?),\s+(?P<company>.+)$",
        ]

        for pattern in patterns:
            match = re.match(pattern, header_clean, re.IGNORECASE)
            if match:
                title = match.group("title").strip(" -–—")
                company = match.group("company").strip(" -–—")
                return title, company

        return header_clean if header_clean else None, None

    def _extract_dates(self, text: str) -> Tuple[Optional[datetime], Optional[datetime]]:
        """Extract start and end dates from text."""
        date_patterns = [
            r"(?P<start>(Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Sept|Oct|Nov|Dec)[a-z]*[\s\-\.]*\d{4})\s*(?:-|–|—|to|until|through|עד)\s*(?P<end>(Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Sept|Oct|Nov|Dec)[a-z]*[\s\-\.]*\d{4}|Present|Current|Now|היום|כיום)",
            r"(?P<start>\d{4})\s*(?:-|–|—|to|until|through|עד)\s*(?P<end>\d{4}|Present|Current|Now|היום|כיום)",
        ]

        for pattern in date_patterns:
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                start = self._safe_parse_date(match.group("start"))
                end_raw = match.group("end")
                if end_raw and re.search(r"Present|Current|Now|היום|כיום", end_raw, re.IGNORECASE):
                    end = None
                else:
                    end = self._safe_parse_date(end_raw)
                return start, end

        # Fallback: detect single years in chronological order
        years = re.findall(r"(19|20)\d{2}", text)
        if years:
            start = self._safe_parse_date(years[0])
            end = self._safe_parse_date(years[1]) if len(years) > 1 else None
            return start, end

        return None, None

    def _safe_parse_date(self, value: str) -> Optional[datetime]:
        """Parse date string safely."""
        try:
            parsed = date_parser.parse(value, default=datetime(1900, 1, 1))
            if parsed.year < 1940 or parsed.year > datetime.now().year + 1:
                return None
            return parsed
        except Exception:
            return None

    def _calculate_duration(
        self, start_date: Optional[datetime], end_date: Optional[datetime]
    ) -> Tuple[Optional[int], Optional[str]]:
        """Calculate duration in months and human readable string."""
        if not start_date:
            return None, None
        end = end_date or datetime.now()
        if end < start_date:
            return None, None

        delta = relativedelta(end, start_date)
        months = delta.years * 12 + delta.months
        if months <= 0 and delta.days < 15:
            return 1, "1 month"

        parts = []
        if delta.years:
            parts.append(f"{delta.years} year{'s' if delta.years > 1 else ''}")
        if delta.months:
            parts.append(f"{delta.months} month{'s' if delta.months > 1 else ''}")
        if not parts:
            parts.append("Less than a month")

        return months or 1, ", ".join(parts)

    def _extract_technologies(self, text: str) -> List[str]:
        """Extract list of technologies mentioned in the experience text."""
        text_lower = text.lower()
        technologies = set()

        for keyword in TECH_KEYWORDS_EN:
            if keyword in text_lower:
                technologies.add(keyword.title())

        for keyword in TECH_KEYWORDS_HE:
            if keyword.lower() in text_lower:
                technologies.add(keyword)

        # Also include technologies already captured in skills via Counter
        tokens = re.findall(r"[A-Za-z0-9\#\+\.\-]+", text)
        counter = Counter(token.lower() for token in tokens if len(token) > 2)
        frequent = [token for token, count in counter.items() if count >= 2]
        for token in frequent:
            if token in TECH_KEYWORDS_EN and token.title() not in technologies:
                technologies.add(token.title())

        return sorted(technologies)

