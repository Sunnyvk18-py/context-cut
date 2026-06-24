"""Auto-prune message history to last N turns."""

from __future__ import annotations

import copy
import logging

from contextcut.models.report import LLMIntercept
from contextcut.patchers.base import BasePatcher

logger = logging.getLogger(__name__)
KEEP_TURNS = 10


class HistoryPruner(BasePatcher):
    def patch(self, intercepts: list[LLMIntercept]) -> list[LLMIntercept]:
        result = copy.deepcopy(intercepts)
        for intercept in result:
            system = [m for m in intercept.input_messages if m.get("role") == "system"]
            rest = [m for m in intercept.input_messages if m.get("role") != "system"]
            if len(rest) <= KEEP_TURNS * 2:
                continue
            pruned_count = len(rest) - KEEP_TURNS * 2
            intercept.input_messages = system + rest[-KEEP_TURNS * 2 :]
            logger.info(
                "HistoryPruner: removed %d messages from node %s",
                pruned_count,
                intercept.node_name,
            )
        return result
