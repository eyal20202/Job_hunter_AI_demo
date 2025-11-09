"""
Keyword-based matching and scoring for job postings.
"""
from __future__ import annotations

import math
import re
from dataclasses import dataclass
from typing import Dict, Iterable, List, Optional, Tuple

from loguru import logger

from app.core.search_config import JOB_SEARCH_CONFIG, KeywordRules


def _normalise_tokens(values: Iterable[str]) -> List[str]:
    tokens: List[str] = []
    for value in values:
        if not value:
            continue
        cleaned = re.sub(r"[\r\n]+", " ", value)
        for token in re.split(r"[\\s,;|/]+", cleaned):
            token = token.strip()
            if len(token) > 1:
                tokens.append(token.lower())
    return tokens


@dataclass
class MatchResult:
    score: float
    matched_required: List[str]
    matched_preferred: List[str]
    matched_job_types: List[str]
    matched_locations: List[str]
    excluded_terms: List[str]


class KeywordMatcher:
    """Compute match score for job postings based on configured keyword rules."""

    def __init__(self, rules: Optional[KeywordRules] = None):
        self.rules = rules or JOB_SEARCH_CONFIG.keyword_rules
        self._required = [kw.lower() for kw in self.rules.required]
        self._preferred = [kw.lower() for kw in self.rules.preferred]
        self._exclude = [kw.lower() for kw in self.rules.exclude]
        self._job_types = [kw.lower() for kw in self.rules.job_types]
        self._locations = [kw.lower() for kw in self.rules.locations]

    def score_job(self, job: Dict[str, Optional[str]]) -> MatchResult:
        """
        Calculate a match score (0-100) for the given job data.
        """
        haystack_tokens = self._build_haystack(job)

        required_hits = self._intersections(haystack_tokens, self._required)
        preferred_hits = self._intersections(haystack_tokens, self._preferred)
        exclude_hits = self._intersections(haystack_tokens, self._exclude)
        job_type_hits = self._intersections(haystack_tokens, self._job_types)
        location_hits = self._intersections(haystack_tokens, self._locations)

        if self._required and len(required_hits) < len(self._required):
            score = 0.0
        elif exclude_hits:
            score = 0.0
        else:
            score = self._compute_score(required_hits, preferred_hits, job_type_hits, location_hits)

        return MatchResult(
            score=round(min(max(score, 0.0), 100.0), 2),
            matched_required=required_hits,
            matched_preferred=preferred_hits,
            matched_job_types=job_type_hits,
            matched_locations=location_hits,
            excluded_terms=exclude_hits,
        )

    def _build_haystack(self, job: Dict[str, Optional[str]]) -> List[str]:
        text_fields = [
            job.get("title") or "",
            job.get("company") or "",
            job.get("location") or "",
            job.get("description") or "",
            job.get("requirements") or "",
            job.get("job_type") or "",
        ]
        return _normalise_tokens(text_fields)

    def _intersections(self, haystack: List[str], needles: List[str]) -> List[str]:
        matches: List[str] = []
        haystack_joined = " ".join(haystack)
        for needle in needles:
            if not needle:
                continue
            if needle in haystack_joined:
                matches.append(needle)
        return matches

    def _compute_score(
        self,
        required_hits: List[str],
        preferred_hits: List[str],
        job_type_hits: List[str],
        location_hits: List[str],
    ) -> float:
        base_score = 40.0 if self._required else 0.0
        if self._required:
            base_score += 40.0 * (len(required_hits) / len(self._required))

        preferred_score = 0.0
        if self._preferred:
            preferred_score = 25.0 * (len(preferred_hits) / len(self._preferred))

        job_type_score = 0.0
        if self._job_types:
            job_type_score = 15.0 * (len(job_type_hits) / len(self._job_types))

        location_bonus = 10.0 if location_hits else 0.0

        raw_score = base_score + preferred_score + job_type_score + location_bonus
        return min(raw_score, 100.0)

