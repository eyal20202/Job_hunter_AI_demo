"""Auto-apply provider registry."""
from .base import AutoApplyProvider  # noqa: F401
from .providers import (  # noqa: F401
    LinkedInAutoApplyProvider,
    AllJobsAutoApplyProvider,
    DrushimAutoApplyProvider,
    JobMasterAutoApplyProvider,
    ComeetAutoApplyProvider,
    IndeedAutoApplyProvider,
    GenericAutoApplyProvider,
)

