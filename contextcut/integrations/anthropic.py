"""Anthropic API interceptor."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

from contextcut.models.report import LLMIntercept


class AnthropicInterceptor:
    _original_sync = None
    _original_async = None
    _patch_count = 0

    def __init__(self, model: str = "claude-sonnet-4") -> None:
        self.model = model
        self.intercepts: list[LLMIntercept] = []

    def get_intercepts(self) -> list[LLMIntercept]:
        return list(self.intercepts)

    def _record(self, messages: Any, response: Any, tools: Any = None) -> None:
        usage = getattr(response, "usage", None)
        input_tokens = getattr(usage, "input_tokens", 0) if usage else 0
        output_tokens = getattr(usage, "output_tokens", 0) if usage else 0

        output_text = ""
        content = getattr(response, "content", None)
        if content and len(content) > 0:
            output_text = getattr(content[0], "text", "") or ""

        msgs = []
        if isinstance(messages, list):
            for m in messages:
                if isinstance(m, dict):
                    msgs.append(m)
                else:
                    msgs.append({"role": getattr(m, "role", "user"),
                                 "content": getattr(m, "content", "")})

        self.intercepts.append(
            LLMIntercept(
                node_name=f"anthropic_call_{len(self.intercepts) + 1}",
                model=self.model,
                input_messages=msgs,
                output=output_text,
                tool_schemas=tools or [],
                input_tokens=int(input_tokens or 0),
                output_tokens=int(output_tokens or 0),
                timestamp=datetime.now(timezone.utc),
            )
        )

    def __enter__(self) -> AnthropicInterceptor:
        AnthropicInterceptor._patch_count += 1
        if AnthropicInterceptor._patch_count == 1:
            self._apply_patch()
        return self

    def __exit__(self, *args: Any) -> None:
        AnthropicInterceptor._patch_count -= 1
        if AnthropicInterceptor._patch_count == 0:
            self._restore_patch()

    async def __aenter__(self) -> AnthropicInterceptor:
        return self.__enter__()

    async def __aexit__(self, *args: Any) -> None:
        self.__exit__(*args)

    def _apply_patch(self) -> None:
        try:
            from anthropic.resources.messages import Messages, AsyncMessages

            AnthropicInterceptor._original_sync = Messages.create
            AnthropicInterceptor._original_async = AsyncMessages.create

            def patched_sync(self_msg: Any, *args: Any, **kwargs: Any) -> Any:
                inst = _get_active_anthropic()
                resp = AnthropicInterceptor._original_sync(self_msg, *args, **kwargs)
                if inst:
                    inst._record(kwargs.get("messages", []), resp, kwargs.get("tools"))
                return resp

            async def patched_async(self_msg: Any, *args: Any, **kwargs: Any) -> Any:
                inst = _get_active_anthropic()
                resp = await AnthropicInterceptor._original_async(self_msg, *args, **kwargs)
                if inst:
                    inst._record(kwargs.get("messages", []), resp, kwargs.get("tools"))
                return resp

            Messages.create = patched_sync
            AsyncMessages.create = patched_async
        except ImportError:
            pass

    def _restore_patch(self) -> None:
        try:
            from anthropic.resources.messages import Messages, AsyncMessages

            if AnthropicInterceptor._original_sync:
                Messages.create = AnthropicInterceptor._original_sync
            if AnthropicInterceptor._original_async:
                AsyncMessages.create = AnthropicInterceptor._original_async
        except ImportError:
            pass


_active_anthropic_interceptors: list[AnthropicInterceptor] = []


def _get_active_anthropic() -> AnthropicInterceptor | None:
    return _active_anthropic_interceptors[-1] if _active_anthropic_interceptors else None
