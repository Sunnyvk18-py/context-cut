"""Detect repeated static system prompts."""

from __future__ import annotations

from contextcut.models.report import LLMIntercept, WasteIssue
from contextcut.tokenizers.counter import UniversalTokenCounter
from contextcut.tokenizers.pricing import compute_cost

CACHE_SNIPPET = '''# Enable prompt caching for Anthropic:
system_message = {
    "role": "system",
    "content": [{"type": "text", "text": SYSTEM_PROMPT, "cache_control": {"type": "ephemeral"}}]
}
# OpenAI: use cached prefix via prompt caching beta or store system in session.'''


class SystemPromptAnalyzer:
    def analyze(self, intercepts: list[LLMIntercept]) -> list[WasteIssue]:
        if len(intercepts) < 3:
            return []

        counter = UniversalTokenCounter()
        prompts: list[tuple[str, int, str]] = []

        for intercept in intercepts:
            for msg in intercept.input_messages:
                if msg.get("role") == "system":
                    content = str(msg.get("content", ""))
                    tokens = counter.count(content, intercept.model)
                    if tokens > 50:
                        prompts.append((content, tokens, intercept.node_name))

        if len(prompts) < 3:
            return []

        first_content, per_call, _ = prompts[0]
        if not all(p[0] == first_content for p in prompts):
            return []

        count = len(prompts)
        wasted = per_call * (count - 1)
        model = intercepts[0].model
        saving_usd = compute_cost(int(wasted * 0.9), 0, model)

        return [
            WasteIssue(
                issue_type="system_prompt_repeat",
                severity="high" if count > 5 else "medium",
                node_name="",
                description=(
                    f"Identical {per_call:,}-token system prompt sent {count} times "
                    f"({wasted:,} tokens wasted)"
                ),
                wasted_tokens=wasted,
                fix_suggestion=(
                    f"Your {per_call:,}-token system prompt is identical across all {count} "
                    f"calls. Enable prompt caching with cache_control to pay 10% of input "
                    f"cost on cached turns. Estimated saving: ${saving_usd:.4f}/1000 runs."
                ),
                auto_patchable=False,
                estimated_saving_tokens=int(wasted * 0.9),
                estimated_saving_usd=round(saving_usd, 4),
                code_snippet=CACHE_SNIPPET,
            )
        ]
