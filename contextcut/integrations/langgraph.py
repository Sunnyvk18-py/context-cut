"""LangGraph / LangChain callback integration."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any
from uuid import UUID

from langchain_core.callbacks import BaseCallbackHandler

from contextcut.models.report import LLMIntercept


class LangGraphContextCutCallback(BaseCallbackHandler):
    def __init__(self, model: str = "gpt-4o") -> None:
        super().__init__()
        self.model = model
        self.intercepts: list[LLMIntercept] = []
        self._pending: dict[str, dict[str, Any]] = {}

    def get_intercepts(self) -> list[LLMIntercept]:
        return list(self.intercepts)

    def on_chain_start(
        self,
        serialized: dict[str, Any],
        inputs: dict[str, Any],
        *,
        run_id: UUID,
        **kwargs: Any,
    ) -> None:
        node_name = "unknown"
        if serialized:
            node_name = serialized.get("name", serialized.get("id", ["unknown"])[-1])
        self._pending[str(run_id)] = {"node_name": str(node_name)}

    def on_llm_start(
        self,
        serialized: dict[str, Any],
        prompts: list[str],
        *,
        run_id: UUID,
        parent_run_id: UUID | None = None,
        tags: list[str] | None = None,
        metadata: dict[str, Any] | None = None,
        **kwargs: Any,
    ) -> None:
        messages = kwargs.get("invocation_params", {}).get("messages", [])
        if not messages:
            messages = [{"role": "user", "content": p} for p in prompts]

        tools = kwargs.get("invocation_params", {}).get("tools", [])
        node_name = "unknown"
        if parent_run_id and str(parent_run_id) in self._pending:
            node_name = self._pending[str(parent_run_id)]["node_name"]

        self._pending[str(run_id)] = {
            "node_name": node_name,
            "messages": messages,
            "tools": tools,
            "model": kwargs.get("invocation_params", {}).get("model", self.model),
            "started": datetime.now(timezone.utc),
        }

    def on_llm_end(
        self,
        response: Any,
        *,
        run_id: UUID,
        **kwargs: Any,
    ) -> None:
        pending = self._pending.pop(str(run_id), {})
        output_text = ""
        input_tokens = 0
        output_tokens = 0

        if hasattr(response, "generations") and response.generations:
            gen = response.generations[0][0]
            output_text = getattr(gen, "text", "") or ""
            if hasattr(gen, "message"):
                output_text = getattr(gen.message, "content", output_text)

        llm_output = getattr(response, "llm_output", None) or {}
        token_usage = llm_output.get("token_usage", {})
        input_tokens = token_usage.get("prompt_tokens", 0)
        output_tokens = token_usage.get("completion_tokens", 0)

        self.intercepts.append(
            LLMIntercept(
                node_name=pending.get("node_name", "unknown"),
                model=pending.get("model", self.model),
                input_messages=pending.get("messages", []),
                output=output_text,
                tool_schemas=pending.get("tools", []),
                input_tokens=int(input_tokens or 0),
                output_tokens=int(output_tokens or 0),
                timestamp=pending.get("started", datetime.now(timezone.utc)),
            )
        )
