"""Replace duplicate context blocks with cache placeholders."""

from __future__ import annotations

import copy
import hashlib
import logging

from contextcut.models.report import LLMIntercept
from contextcut.patchers.base import BasePatcher
from contextcut.tokenizers.counter import UniversalTokenCounter

logger = logging.getLogger(__name__)


class ContextDeduplicator(BasePatcher):
    def patch(self, intercepts: list[LLMIntercept]) -> list[LLMIntercept]:
        result = copy.deepcopy(intercepts)
        counter = UniversalTokenCounter()
        seen: set[str] = set()

        for intercept in result:
            new_messages = []
            for msg in intercept.input_messages:
                content = str(msg.get("content", ""))
                if len(content) < 200:
                    new_messages.append(msg)
                    continue
                h = hashlib.sha256(content.encode()).hexdigest()
                if h in seen:
                    tokens = counter.count(content, intercept.model)
                    placeholder = (
                        f"[CONTEXT CACHED: {h[:8]} — {tokens} tokens]"
                    )
                    new_messages.append({**msg, "content": placeholder})
                    logger.info(
                        "ContextDeduplicator: replaced duplicate block in %s",
                        intercept.node_name,
                    )
                else:
                    seen.add(h)
                    new_messages.append(msg)
            intercept.input_messages = new_messages
        return result
