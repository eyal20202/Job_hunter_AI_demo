"""Base classes and utilities for auto-apply providers."""
from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Optional

from loguru import logger

from app.models.job import Job
from app.models.user import User
from app.services.application_types import ApplicationAssets, ApplicationResult


class AutoApplyProvider(ABC):
    """Abstract provider responsible for submitting job applications automatically."""

    provider_name: str = "generic"

    def __init__(self, assets: ApplicationAssets):
        self.assets = assets

    @property
    def credentials(self) -> dict:
        """Convenience accessor for provider credentials."""
        return self.assets.credentials.get(self.provider_name, {})

    def _build_result(
        self,
        job: Job,
        success: bool,
        message: str,
        confirmation: Optional[str] = None,
    ) -> ApplicationResult:
        return ApplicationResult(
            job_id=job.id,
            success=success,
            message=message,
            confirmation=confirmation,
            provider=self.provider_name,
        )

    def info(self, message: str, **extra) -> None:
        logger.info(f"[AutoApply][{self.provider_name}] {message}", extra=extra)

    def warning(self, message: str, **extra) -> None:
        logger.warning(f"[AutoApply][{self.provider_name}] {message}", extra=extra)

    def error(self, message: str, **extra) -> None:
        logger.error(f"[AutoApply][{self.provider_name}] {message}", extra=extra)

    @abstractmethod
    def apply(self, job: Job, user: User) -> ApplicationResult:
        """Perform auto-apply flow for the given job and user."""

