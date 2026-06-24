"""Detect oversized tool schemas."""

from __future__ import annotations

import json

from contextcut.models.report import LLMIntercept, WasteIssue
from contextcut.tokenizers.counter import UniversalTokenCounter
from contextcut.tokenizers.pricing import compute_cost


class ToolBloatAnalyzer:
    def analyze(self, intercepts: list[LLMIntercept]) -> list[WasteIssue]:
        counter = UniversalTokenCounter()
        issues: list[WasteIssue] = []
        seen_schemas: dict[str, list[str]] = {}

        for intercept in intercepts:
            if not intercept.tool_schemas:
                continue
            tool_tokens = counter.count_tools(intercept.tool_schemas, intercept.model)
            if tool_tokens <= 300:
                continue

            schema_key = json.dumps(intercept.tool_schemas, sort_keys=True)[:200]
            seen_schemas.setdefault(schema_key, []).append(intercept.node_name)

            minified = json.dumps(intercept.tool_schemas, separators=(",", ":"))
            for tool in intercept.tool_schemas:
                fn = tool.get("function", tool)
                desc = fn.get("description", "")
                if len(desc) > 100:
                    minified = minified.replace(desc, desc[:80] + "...")
            min_tokens = counter.count(minified, intercept.model)
            saving = max(0, tool_tokens - min_tokens)
            saving_usd = compute_cost(saving, 0, intercept.model)

            if tool_tokens > 3000:
                severity = "critical"
            elif tool_tokens > 1500:
                severity = "high"
            else:
                severity = "medium"

            tool_name = intercept.tool_schemas[0].get("function", {}).get("name", "tool")
            issues.append(
                WasteIssue(
                    issue_type="tool_bloat",
                    severity=severity,
                    node_name=intercept.node_name,
                    description=(
                        f"Tool schemas consume {tool_tokens:,} tokens in node "
                        f"'{intercept.node_name}'"
                    ),
                    wasted_tokens=saving,
                    fix_suggestion=(
                        f"Minify tool schema for '{tool_name}': remove whitespace and "
                        f"optional fields to save ~{saving:,} tokens "
                        f"(current: {tool_tokens:,} tokens, minified: {min_tokens:,} tokens)"
                    ),
                    auto_patchable=True,
                    estimated_saving_tokens=saving,
                    estimated_saving_usd=round(saving_usd, 4),
                )
            )

        return issues
