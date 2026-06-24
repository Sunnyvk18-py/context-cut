"""Detect re-sent identical context blocks."""

from __future__ import annotations

import hashlib

from contextcut.models.report import LLMIntercept, WasteIssue
from contextcut.tokenizers.counter import UniversalTokenCounter
from contextcut.tokenizers.pricing import compute_cost


class RedundancyAnalyzer:
    def analyze(self, intercepts: list[LLMIntercept]) -> list[WasteIssue]:
        if len(intercepts) < 2:
            return []

        counter = UniversalTokenCounter()
        block_map: dict[str, tuple[int, list[str]]] = {}

        for intercept in intercepts:
            for msg in intercept.input_messages:
                content = str(msg.get("content", ""))
                if len(content) < 200:
                    continue
                h = hashlib.sha256(content.encode()).hexdigest()
                tokens = counter.count(content, intercept.model)
                if h in block_map:
                    block_map[h] = (tokens, block_map[h][1] + [intercept.node_name])
                else:
                    block_map[h] = (tokens, [intercept.node_name])

        issues: list[WasteIssue] = []
        for h, (tokens, nodes) in block_map.items():
            if len(nodes) < 2:
                continue
            wasted = tokens * (len(nodes) - 1)
            model = intercepts[0].model
            saving_usd = compute_cost(wasted, 0, model)

            if wasted > 5000:
                severity = "critical"
            elif wasted > 2000:
                severity = "high"
            elif wasted > 500:
                severity = "medium"
            else:
                severity = "low"

            nodes_str = " and ".join(nodes[:3])
            issues.append(
                WasteIssue(
                    issue_type="redundant_context",
                    severity=severity,
                    node_name=nodes[0],
                    description=(
                        f"Identical {tokens:,}-token context block repeated "
                        f"across {len(nodes)} intercept(s)"
                    ),
                    wasted_tokens=wasted,
                    fix_suggestion=(
                        f"Cache the {tokens:,}-token context block that repeats "
                        f"across nodes {nodes_str} using prompt caching "
                        f"(saves ~{wasted:,} tokens at ${saving_usd:.4f} per run)"
                    ),
                    auto_patchable=True,
                    estimated_saving_tokens=wasted,
                    estimated_saving_usd=round(saving_usd, 4),
                )
            )
        return issues
