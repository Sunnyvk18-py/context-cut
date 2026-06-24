"""Flag system prompts for caching (no intercept mutation)."""

from __future__ import annotations

import copy
import logging

from contextcut.models.report import LLMIntercept
from contextcut.patchers.base import BasePatcher

logger = logging.getLogger(__name__)


class SystemPromptCacher(BasePatcher):
    """System prompt caching requires API-level changes — passthrough with logging."""

    def patch(self, intercepts: list[LLMIntercept]) -> list[LLMIntercept]:
        result = copy.deepcopy(intercepts)
        logger.info(
            "SystemPromptCacher: flagged system prompts for caching "
            "(apply cache_control at API level)"
        )
        return result
