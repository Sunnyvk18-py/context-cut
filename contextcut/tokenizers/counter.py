"""Universal token counter — never raises."""

from __future__ import annotations

import json
import logging
from typing import Any

logger = logging.getLogger(__name__)

try:
    import tiktoken
except ImportError:  # pragma: no cover
    tiktoken = None  # type: ignore


class UniversalTokenCounter:
    def __init__(self) -> None:
        self._encodings: dict[str, Any] = {}

    def _encoding_for(self, model: str) -> Any | None:
        if tiktoken is None:
            return None
        if model in self._encodings:
            return self._encodings[model]
        m = model.lower()
        try:
            if "gpt-4" in m or m.startswith("o"):
                enc = tiktoken.get_encoding("o200k_base")
            elif "claude" in m:
                enc = tiktoken.get_encoding("cl100k_base")
            else:
                enc = tiktoken.get_encoding("cl100k_base")
        except Exception:
            try:
                enc = tiktoken.encoding_for_model(model)
            except Exception:
                enc = tiktoken.get_encoding("cl100k_base")
        self._encodings[model] = enc
        return enc

    def count(self, text: str, model: str = "gpt-4o") -> int:
        if not text:
            return 0
        try:
            enc = self._encoding_for(model)
            if enc is not None:
                return len(enc.encode(text))
        except Exception:
            pass
        return max(1, len(text) // 4)

    def count_messages(self, messages: list[dict[str, Any]], model: str = "gpt-4o") -> int:
        total = 0
        for msg in messages:
            content = msg.get("content", "")
            if isinstance(content, list):
                for part in content:
                    if isinstance(part, dict):
                        total += self.count(str(part.get("text", "")), model)
                    else:
                        total += self.count(str(part), model)
            else:
                total += self.count(str(content), model)
            total += 4
        return total

    def count_tool_schema(self, tool: dict[str, Any], model: str = "gpt-4o") -> int:
        try:
            return self.count(json.dumps(tool), model)
        except Exception:
            return self.count(str(tool), model)

    def count_tools(self, tools: list[dict[str, Any]], model: str = "gpt-4o") -> int:
        return sum(self.count_tool_schema(t, model) for t in tools)
