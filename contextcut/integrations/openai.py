"""OpenAI API interceptor."""

from __future__ import annotations

import copy
from datetime import datetime, timezone
from typing import Any

from contextcut.models.report import LLMIntercept


class OpenAIInterceptor:
    _original_sync = None
    _original_async = None
    _patch_count = 0

    def __init__(self, model: str = "gpt-4o") -> None:
        self.model = model
        self.intercepts: list[LLMIntercept] = []

    def get_intercepts(self) -> list[LLMIntercept]:
        return list(self.intercepts)

    def _record(self, messages: Any, response: Any, tools: Any = None) -> None:
        usage = getattr(response, "usage", None) or {}
        if isinstance(response, dict):
            usage = response.get("usage", {})

        input_tokens = getattr(usage, "prompt_tokens", None) or usage.get("prompt_tokens", 0)
        output_tokens = getattr(usage, "completion_tokens", None) or usage.get(
            "completion_tokens", 0
        )

        output_text = ""
        if hasattr(response, "choices") and response.choices:
            msg = response.choices[0].message
            output_text = getattr(msg, "content", "") or ""
        elif isinstance(response, dict):
            choices = response.get("choices", [])
            if choices:
                output_text = choices[0].get("message", {}).get("content", "")

        msgs = messages if isinstance(messages, list) else []
        tool_list = tools if isinstance(tools, list) else []

        self.intercepts.append(
            LLMIntercept(
                node_name=f"openai_call_{len(self.intercepts) + 1}",
                model=self.model,
                input_messages=[m if isinstance(m, dict) else dict(m) for m in msgs],
                output=output_text,
                tool_schemas=tool_list,
                input_tokens=int(input_tokens or 0),
                output_tokens=int(output_tokens or 0),
                timestamp=datetime.now(timezone.utc),
            )
        )

    def __enter__(self) -> OpenAIInterceptor:
        OpenAIInterceptor._patch_count += 1
        if OpenAIInterceptor._patch_count == 1:
            self._apply_patch()
        return self

    def __exit__(self, *args: Any) -> None:
        OpenAIInterceptor._patch_count -= 1
        if OpenAIInterceptor._patch_count == 0:
            self._restore_patch()

    async def __aenter__(self) -> OpenAIInterceptor:
        return self.__enter__()

    async def __aexit__(self, *args: Any) -> None:
        self.__exit__(*args)

    def _apply_patch(self) -> None:
        try:
            import openai

            if hasattr(openai, "ChatCompletion"):
                OpenAIInterceptor._original_sync = openai.ChatCompletion.create

                def patched_create(*args: Any, **kwargs: Any) -> Any:
                    inst = _active_openai_interceptor
                    resp = OpenAIInterceptor._original_sync(*args, **kwargs)
                    if inst:
                        inst._record(kwargs.get("messages", []), resp, kwargs.get("tools"))
                    return resp

                openai.ChatCompletion.create = patched_create

            from openai.resources.chat.completions import Completions

            OpenAIInterceptor._original_async = Completions.create

            async def patched_async_create(self_comp: Any, *args: Any, **kwargs: Any) -> Any:
                inst = _active_openai_interceptor
                resp = await OpenAIInterceptor._original_async(self_comp, *args, **kwargs)
                if inst:
                    inst._record(kwargs.get("messages", []), resp, kwargs.get("tools"))
                return resp

            Completions.create = patched_async_create
        except ImportError:
            pass

    def _restore_patch(self) -> None:
        try:
            import openai
            from openai.resources.chat.completions import Completions

            if OpenAIInterceptor._original_sync and hasattr(openai, "ChatCompletion"):
                openai.ChatCompletion.create = OpenAIInterceptor._original_sync
            if OpenAIInterceptor._original_async:
                Completions.create = OpenAIInterceptor._original_async
        except ImportError:
            pass


_active_openai_interceptor: OpenAIInterceptor | None = None
