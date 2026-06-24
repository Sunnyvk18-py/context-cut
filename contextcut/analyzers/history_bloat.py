"""Detect unpruned message history."""

from __future__ import annotations

from contextcut.models.report import LLMIntercept, WasteIssue
from contextcut.tokenizers.counter import UniversalTokenCounter
from contextcut.tokenizers.pricing import compute_cost

KEEP_TURNS = 10


class HistoryBloatAnalyzer:
    def analyze(self, intercepts: list[LLMIntercept]) -> list[WasteIssue]:
        counter = UniversalTokenCounter()
        issues: list[WasteIssue] = []

        for intercept in intercepts:
            messages = intercept.input_messages
            total_input = intercept.input_tokens or counter.count_messages(messages, intercept.model)
            if total_input == 0:
                continue

            history_msgs = []
            for i, msg in enumerate(messages):
                if msg.get("role") == "system":
                    continue
                if i < len(messages) - 1:
                    history_msgs.append(msg)

            history_tokens = counter.count_messages(history_msgs, intercept.model)
            if history_tokens == 0:
                continue

            pct = 100 * history_tokens / total_input
            if pct <= 30 and len(history_msgs) < 20:
                continue

            keep_msgs = history_msgs[-KEEP_TURNS * 2 :] if history_msgs else []
            keep_tokens = counter.count_messages(keep_msgs, intercept.model)
            saving = max(0, history_tokens - keep_tokens)
            saving_usd = compute_cost(saving, 0, intercept.model)

            consecutive = sum(
                1
                for other in intercepts
                if other.input_messages[-3:] == intercept.input_messages[-3:]
            )
            severity = "critical" if consecutive >= 3 or pct > 50 else "high"

            issues.append(
                WasteIssue(
                    issue_type="history_bloat",
                    severity=severity,
                    node_name=intercept.node_name,
                    description=(
                        f"Message history is {history_tokens:,} tokens ({pct:.0f}% of input) "
                        f"in node '{intercept.node_name}'"
                    ),
                    wasted_tokens=saving,
                    fix_suggestion=(
                        f"Prune message history to last {KEEP_TURNS} turns or summarize "
                        f"turns older than {KEEP_TURNS}: current history is {history_tokens:,} "
                        f"tokens ({pct:.0f}% of your context). Estimated saving: "
                        f"{saving:,} tokens per call."
                    ),
                    auto_patchable=True,
                    estimated_saving_tokens=saving,
                    estimated_saving_usd=round(saving_usd, 4),
                )
            )
        return issues
