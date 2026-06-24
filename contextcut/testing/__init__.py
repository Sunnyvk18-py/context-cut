"""Mock LLM for zero-API-key testing."""

from __future__ import annotations

import copy
import hashlib
import json
from datetime import datetime, timezone
from typing import Any

from contextcut.models.report import LLMIntercept
from contextcut.tokenizers.counter import UniversalTokenCounter

_active_mock_interceptor: "MockLLMInterceptor | None" = None


class MockLLM:
    def __init__(
        self,
        model: str = "gpt-4o",
        *,
        simulate_history_bloat: bool = False,
        simulate_tool_bloat: bool = False,
        simulate_redundant_context: bool = False,
    ) -> None:
        self.model = model
        self.simulate_history_bloat = simulate_history_bloat
        self.simulate_tool_bloat = simulate_tool_bloat
        self.simulate_redundant_context = simulate_redundant_context
        self._history: list[dict[str, str]] = []
        self._call_count = 0
        self._redundant_block = "Context block for retrieval. " * 200
        self._counter = UniversalTokenCounter()

    def get_history(self) -> list[dict[str, str]]:
        if not self.simulate_history_bloat:
            return copy.deepcopy(self._history)
        bloated = [
            {
                "role": "user" if i % 2 == 0 else "assistant",
                "content": f"Prior turn {i}: detailed conversation about project metrics and KPIs.",
            }
            for i in range(20)
        ]
        return bloated + copy.deepcopy(self._history)

    def get_bloated_tool_schemas(self) -> list[dict[str, Any]]:
        if not self.simulate_tool_bloat:
            return []
        return [
            {
                "type": "function",
                "function": {
                    "name": f"tool_{i}",
                    "description": "Verbose tool description with many details. " * 8,
                    "parameters": {
                        "type": "object",
                        "properties": {"query": {"type": "string"}},
                        "required": ["query"],
                    },
                },
            }
            for i in range(10)
        ]

    async def chat(
        self,
        messages: list[dict[str, Any]],
        tools: list[dict[str, Any]] | None = None,
    ) -> dict[str, Any]:
        self._call_count += 1
        msgs = copy.deepcopy(messages)
        if self.simulate_redundant_context:
            msgs.insert(1, {"role": "user", "content": self._redundant_block})

        input_tokens = self._counter.count_messages(msgs, self.model)
        if tools:
            input_tokens += self._counter.count_tools(tools, self.model)
        output_text = f"Mock response for call {self._call_count}"
        output_tokens = self._counter.count(output_text, self.model)

        intercept = LLMIntercept(
            node_name=f"step_{self._call_count}",
            model=self.model,
            input_messages=msgs,
            output=output_text,
            input_tokens=input_tokens,
            output_tokens=output_tokens,
            tool_schemas=tools or [],
            timestamp=datetime.now(timezone.utc),
            raw_context_hash=hashlib.sha256(
                json.dumps(msgs, sort_keys=True).encode()
            ).hexdigest(),
        )
        if _active_mock_interceptor:
            _active_mock_interceptor.intercepts.append(intercept)

        self._history.append({"role": "assistant", "content": output_text})
        return {
            "choices": [{"message": {"role": "assistant", "content": output_text}}],
            "usage": {
                "prompt_tokens": input_tokens,
                "completion_tokens": output_tokens,
                "total_tokens": input_tokens + output_tokens,
            },
        }


class MockLLMInterceptor:
    def __init__(self, model: str = "mock") -> None:
        self.model = model
        self.intercepts: list[LLMIntercept] = []

    def get_intercepts(self) -> list[LLMIntercept]:
        return list(self.intercepts)

    async def __aenter__(self) -> MockLLMInterceptor:
        global _active_mock_interceptor
        _active_mock_interceptor = self
        return self

    async def __aexit__(self, *args: Any) -> None:
        global _active_mock_interceptor
        _active_mock_interceptor = None
