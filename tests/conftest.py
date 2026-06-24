"""Shared pytest fixtures."""

from __future__ import annotations

from datetime import datetime, timezone

import pytest

from contextcut.models.report import LLMIntercept
from contextcut.testing import MockLLM


@pytest.fixture
def mock_llm():
    return MockLLM(
        model="gpt-4o",
        simulate_history_bloat=True,
        simulate_tool_bloat=True,
        simulate_redundant_context=True,
    )


@pytest.fixture
def sample_intercepts() -> list[LLMIntercept]:
    system = "You are a helpful assistant. " * 40
    history = [
        {"role": "user", "content": f"Turn {i} discussion about metrics."}
        for i in range(15)
    ] + [{"role": "assistant", "content": "Acknowledged."} for _ in range(15)]
    tools = [
        {
            "type": "function",
            "function": {
                "name": f"tool_{i}",
                "description": "Search tool with verbose documentation. " * 40,
                "parameters": {
                    "type": "object",
                    "properties": {"q": {"type": "string", "description": "query"}},
                },
            },
        }
        for i in range(5)
    ]
    block = "Retrieved context block. " * 100
    intercepts = []
    for step in range(3):
        messages = [
            {"role": "system", "content": system},
            *history,
            {"role": "user", "content": block},
            {"role": "user", "content": "Analyze Q4 sales"},
        ]
        intercepts.append(
            LLMIntercept(
                node_name=f"step_{step}",
                model="gpt-4o",
                input_messages=messages,
                output="Done",
                input_tokens=8000,
                output_tokens=100,
                tool_schemas=tools,
                timestamp=datetime.now(timezone.utc),
            )
        )
    return intercepts
