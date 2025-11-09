"""
⚠️ DISCLAIMER:
- Automated job applications may violate terms of service of some platforms.
- Use this tool responsibly and at your own risk.
- LinkedIn and other providers may suspend accounts that use automation.
- Always review applications before submission.
- This module is provided for educational purposes only.
"""
from __future__ import annotations

import os
from copy import deepcopy
from typing import Dict, Iterable, List, Optional

from loguru import logger
from sqlalchemy.orm import Session

from app.core.search_config import JOB_SEARCH_CONFIG
from app.models.job import Job, JobApplication
from app.models.user import User
from app.services.application_types import ApplicationAssets, ApplicationResult
from app.services.auto_apply import (
    AutoApplyProvider,
    LinkedInAutoApplyProvider,
    AllJobsAutoApplyProvider,
    DrushimAutoApplyProvider,
    JobMasterAutoApplyProvider,
    ComeetAutoApplyProvider,
    IndeedAutoApplyProvider,
    GenericAutoApplyProvider,
)

class ApplicationManager:
    """
    Manage auto-apply flows: form detection, CV upload, and persistence.

    The current implementation is a scaffold – it records intent, verifies that required
    files exist, and updates the database. Integration with Selenium/Playwright to actually
    submit application forms can be added incrementally inside `_submit_via_provider`.
    """

    PROVIDER_MAP: Dict[str, AutoApplyProvider] = {
        "linkedin": LinkedInAutoApplyProvider,
        "alljobs": AllJobsAutoApplyProvider,
        "drushim": DrushimAutoApplyProvider,
        "jobmaster": JobMasterAutoApplyProvider,
        "comeet": ComeetAutoApplyProvider,
        "indeed": IndeedAutoApplyProvider,
    }

    def __init__(self, db: Session):
        self.db = db
        self.config = JOB_SEARCH_CONFIG.application
        self.browser = JOB_SEARCH_CONFIG.browser
        self.automation_defaults = JOB_SEARCH_CONFIG.automation

    def validate_assets(self) -> None:
        """Ensure that CV / cover letter templates exist before auto-applying."""
        if self.config.cv_path and not os.path.exists(self.config.cv_path):
            raise FileNotFoundError(f"CV file not found at {self.config.cv_path}")
        if (
            self.config.cover_letter_template
            and not os.path.exists(self.config.cover_letter_template)
        ):
            raise FileNotFoundError(
                f"Cover letter template not found at {self.config.cover_letter_template}"
            )

    def auto_apply_jobs(
        self,
        user: User,
        jobs: Iterable[Job],
        confirm_each: bool = True,
    ) -> List[ApplicationResult]:
        """
        Iterate through jobs, create JobApplication entries, and optionally trigger form submission.
        """
        results: List[ApplicationResult] = []
        self.validate_assets()

        assets = self._build_assets(user)
        submitted = 0
        run_cap = max(1, min(self.config.max_applications_per_run, self.config.max_applications_per_day))
        for job in jobs:
            if submitted >= run_cap:
                results.append(
                    ApplicationResult(
                        job_id=job.id,
                        success=False,
                        message="Auto-apply run limit reached",
                    )
                )
                break

            existing = (
                self.db.query(JobApplication)
                .filter(JobApplication.job_id == job.id, JobApplication.user_id == user.id)
                .first()
            )
            if existing:
                results.append(
                    ApplicationResult(
                        job_id=job.id,
                        success=False,
                        message="Application already exists",
                    )
                )
                continue

            if job.match_score is not None and job.match_score < self.config.min_match_score:
                results.append(
                    ApplicationResult(
                        job_id=job.id,
                        success=False,
                        message=f"Match score {job.match_score} below threshold {self.config.min_match_score}",
                    )
                )
                continue

            if confirm_each:
                logger.info(f"Would apply to job {job.title} @ {job.company} (ID={job.id})")
                # In a full CLI, prompt the user here. For now we treat confirm_each=True as preview-only.
                results.append(
                    ApplicationResult(
                        job_id=job.id,
                        success=False,
                        message="Preview only (confirm_each=True)",
                    )
                )
                continue

            provider_result = self._submit_via_provider(user, job, assets)
            results.append(provider_result)

            if not provider_result.success:
                continue

            confirmation = provider_result.confirmation
            application = JobApplication(
                user_id=user.id,
                job_id=job.id,
                match_score=job.match_score,
                status="pending" if confirmation is None else "submitted",
                application_method="auto",
                notes="Auto-apply initiated by system",
            )
            self.db.add(application)
            self.db.commit()
            self.db.refresh(application)

            submitted += 1
            results.append(
                ApplicationResult(
                    job_id=job.id,
                    success=True,
                    message="Application queued",
                    confirmation=confirmation,
                )
            )

        return results

    def _submit_via_provider(self, user: User, job: Job, assets: ApplicationAssets) -> ApplicationResult:
        """Dispatch to provider-specific automation implementation."""
        source = (job.source or "").lower()
        provider_cls = self.PROVIDER_MAP.get(source, GenericAutoApplyProvider)
        provider = provider_cls(assets)
        try:
            result = provider.apply(job=job, user=user)
        except Exception as exc:  # noqa: BLE001
            logger.exception(f"Auto-apply failed for job {job.id} via {source}: {exc}")
            return ApplicationResult(
                job_id=job.id,
                success=False,
                message=f"Auto-apply failed: {exc}",
                provider=source or "unknown",
            )
        return result

    def _build_assets(self, user: User) -> ApplicationAssets:
        """Create ApplicationAssets bundle shared across providers."""
        config_credentials = getattr(JOB_SEARCH_CONFIG, "credentials", {}) or {}
        credentials = deepcopy(config_credentials)

        def ensure_credentials(group: str, key: str, value: Optional[str]):
            if not value:
                return
            credentials.setdefault(group, {})
            credentials[group][key] = value

        # Merge environment-based credentials
        from app.core.config import settings  # import locally to avoid circular

        ensure_credentials("linkedin", "email", settings.LINKEDIN_EMAIL)
        ensure_credentials("linkedin", "password", settings.LINKEDIN_PASSWORD)
        ensure_credentials("alljobs", "cookies", settings.ALLJOBS_COOKIES)
        ensure_credentials("drushim", "cookies", settings.DRUSHIM_COOKIES)
        ensure_credentials("jobmaster", "cookies", settings.JOBMASTER_COOKIES)
        ensure_credentials("comeet", "api_token", settings.COMEET_API_TOKEN)
        ensure_credentials("indeed", "session_cookie", settings.INDEED_SESSION_COOKIE)
        ensure_credentials("indeed", "locale", settings.INDEED_PREFERRED_LOCALE)

        user_profile = {
            "full_name": user.full_name,
            "email": user.email,
            "phone": user.phone,
            "preferred_location": user.preferred_location,
            "preferred_job_type": user.preferred_job_type,
        }

        return ApplicationAssets(
            cv_path=self.config.cv_path,
            cover_letter_template=self.config.cover_letter_template,
            user_agent=self.browser.user_agent,
            headless=self.browser.headless,
            page_load_timeout=self.browser.page_load_timeout,
            credentials=credentials,
            user_profile=user_profile,
        )

