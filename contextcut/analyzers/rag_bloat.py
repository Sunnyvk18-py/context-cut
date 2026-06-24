"""Detect oversized RAG context chunks."""

from __future__ import annotations

from contextcut.models.report import LLMIntercept, WasteIssue
from contextcut.tokenizers.counter import UniversalTokenCounter
from contextcut.tokenizers.pricing import compute_cost


class RAGBloatAnalyzer:
    def analyze(self, intercepts: list[LLMIntercept]) -> list[WasteIssue]:
        counter = UniversalTokenCounter()
        issues: list[WasteIssue] = []
        rag_blocks: dict[str, list[str]] = {}

        for intercept in intercepts:
            user_msgs = [m for m in intercept.input_messages if m.get("role") == "user"]
            if not user_msgs:
                continue

            task_msg = min(user_msgs, key=lambda m: len(str(m.get("content", ""))))
            rag_tokens = 0
            for msg in intercept.input_messages:
                if msg is task_msg:
                    continue
                content = str(msg.get("content", ""))
                tokens = counter.count(content, intercept.model)
                if tokens > 200:
                    rag_tokens += tokens
                    h = content[:100]
                    rag_blocks.setdefault(h, []).append(intercept.node_name)

            total_input = intercept.input_tokens or counter.count_messages(
                intercept.input_messages, intercept.model
            )
            if rag_tokens == 0 or total_input == 0:
                continue

            pct = 100 * rag_tokens / total_input
            if pct <= 50 and rag_tokens < 600:
                continue

            saving = max(0, rag_tokens - 300 * 4)
            saving_usd = compute_cost(saving, 0, intercept.model)
            avg_chunk = rag_tokens // max(len(rag_blocks), 1)
            repeated = any(len(v) > 1 for v in rag_blocks.values())
            severity = "critical" if repeated else "medium"

            issues.append(
                WasteIssue(
                    issue_type="rag_overload",
                    severity=severity,
                    node_name=intercept.node_name,
                    description=(
                        f"RAG context is {rag_tokens:,} tokens ({pct:.0f}% of input) "
                        f"in node '{intercept.node_name}'"
                    ),
                    wasted_tokens=saving,
                    fix_suggestion=(
                        f"Your RAG context is {rag_tokens:,} tokens ({pct:.0f}% of input). "
                        f"Consider: (1) reduce chunk size from ~{avg_chunk} to ~300 tokens, "
                        f"(2) reduce top_k from 8 to 3-5, (3) add MMR reranking to "
                        f"deduplicate similar chunks. Estimated saving: {saving:,} tokens."
                    ),
                    auto_patchable=False,
                    estimated_saving_tokens=saving,
                    estimated_saving_usd=round(saving_usd, 4),
                )
            )
        return issues
