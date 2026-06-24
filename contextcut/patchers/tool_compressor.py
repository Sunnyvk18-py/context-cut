"""Minify tool schemas."""

from __future__ import annotations

import copy
import json
import logging

from contextcut.models.report import LLMIntercept
from contextcut.patchers.base import BasePatcher

logger = logging.getLogger(__name__)
STRIP_KEYS = {"examples", "default", "$schema", "additionalProperties"}


class ToolCompressor(BasePatcher):
    def patch(self, intercepts: list[LLMIntercept]) -> list[LLMIntercept]:
        result = copy.deepcopy(intercepts)
        for intercept in result:
            compressed = []
            for tool in intercept.tool_schemas:
                t = copy.deepcopy(tool)
                fn = t.get("function", t)
                if "description" in fn and len(fn["description"]) > 80:
                    fn["description"] = fn["description"][:80] + "..."
                params = fn.get("parameters", {})
                if isinstance(params, dict):
                    for key in STRIP_KEYS:
                        params.pop(key, None)
                compressed.append(json.loads(json.dumps(t, separators=(",", ":"))))
            if compressed:
                intercept.tool_schemas = compressed
                logger.info("ToolCompressor: minified schemas in node %s", intercept.node_name)
        return result
