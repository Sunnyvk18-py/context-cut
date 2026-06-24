"""Context budget profiling engine."""

from __future__ import annotations

import hashlib
import json
from collections import defaultdict

from contextcut.analyzers import ALL_ANALYZERS
from contextcut.models.report import (
    ContextReport,
    LLMIntercept,
    NodeProfile,
    WasteIssue,
)
from contextcut.patchers import apply_patches
from contextcut.tokenizers.counter import UniversalTokenCounter
from contextcut.tokenizers.pricing import compute_cost


def _hash_messages(messages: list[dict]) -> str:
    try:
        return hashlib.sha256(json.dumps(messages, sort_keys=True).encode()).hexdigest()
    except Exception:
        return ""


def _categorize(intercept: LLMIntercept, counter: UniversalTokenCounter) -> dict[str, int]:
    messages = intercept.input_messages
    cats = {
        "system_prompt_tokens": 0,
        "history_tokens": 0,
        "tool_schema_tokens": 0,
        "rag_tokens": 0,
        "actual_task_tokens": 0,
    }

    for i, msg in enumerate(messages):
        role = msg.get("role", "")
        content = str(msg.get("content", ""))
        tokens = counter.count(content, intercept.model)
        if role == "system":
            cats["system_prompt_tokens"] += tokens
        elif role in ("assistant", "tool"):
            cats["history_tokens"] += tokens
        elif role == "user":
            if i == len(messages) - 1:
                cats["actual_task_tokens"] += tokens
            else:
                if tokens > 200:
                    cats["rag_tokens"] += tokens
                else:
                    cats["history_tokens"] += tokens

    if intercept.tool_schemas:
        cats["tool_schema_tokens"] = counter.count_tools(intercept.tool_schemas, intercept.model)

    if cats["actual_task_tokens"] == 0:
        for msg in reversed(messages):
            if msg.get("role") == "user":
                cats["actual_task_tokens"] = counter.count(str(msg.get("content", "")), intercept.model)
                break

    return cats


def _waste_score(total: int, savings: int, issues: list[WasteIssue]) -> int:
    critical = any(i.severity == "critical" for i in issues)
    mult = 1.5 if critical else 1.0
    return min(100, int((savings / max(total, 1)) * 100 * mult))


class ContextProfiler:
    def profile(
        self,
        intercepts: list[LLMIntercept],
        *,
        agent_name: str = "agent",
        model: str | None = None,
    ) -> ContextReport:
        return profile(intercepts, agent_name=agent_name, model=model)


def profile(
    intercepts: list[LLMIntercept],
    *,
    agent_name: str = "agent",
    model: str | None = None,
) -> ContextReport:
    if not intercepts:
        return ContextReport(agent_name=agent_name, model=model or "mock")

    resolved = model or intercepts[0].model or "mock"
    counter = UniversalTokenCounter()

    for intercept in intercepts:
        if not intercept.raw_context_hash:
            intercept.raw_context_hash = _hash_messages(intercept.input_messages)

    grouped: dict[str, list[LLMIntercept]] = defaultdict(list)
    for idx, intercept in enumerate(intercepts):
        grouped[intercept.node_name].append(intercept)

    nodes: list[NodeProfile] = []
    total_in = 0
    total_out = 0
    step = 0

    for node_name, node_intercepts in grouped.items():
        agg = {
            "system_prompt_tokens": 0,
            "history_tokens": 0,
            "tool_schema_tokens": 0,
            "rag_tokens": 0,
            "actual_task_tokens": 0,
        }
        n_in = 0
        n_out = 0
        node_model = node_intercepts[0].model or resolved

        for intercept in node_intercepts:
            cats = _categorize(intercept, counter)
            for k, v in cats.items():
                agg[k] += v
            n_in += intercept.input_tokens or sum(agg.values())
            n_out += intercept.output_tokens

        node_total = sum(agg.values()) or n_in
        waste_pct = 100 * (node_total - agg["actual_task_tokens"]) / max(node_total, 1)
        cost = compute_cost(n_in, n_out, node_model)

        nodes.append(
            NodeProfile(
                node_name=node_name,
                step_index=step,
                model=node_model,
                input_tokens=n_in,
                output_tokens=n_out,
                cost_usd=round(cost, 4),
                tool_schema_tokens=agg["tool_schema_tokens"],
                history_tokens=agg["history_tokens"],
                system_prompt_tokens=agg["system_prompt_tokens"],
                rag_tokens=agg["rag_tokens"],
                actual_task_tokens=agg["actual_task_tokens"],
                waste_pct=round(waste_pct, 1),
            )
        )
        total_in += n_in
        total_out += n_out
        step += 1

    issues: list[WasteIssue] = []
    for analyzer in ALL_ANALYZERS:
        issues.extend(analyzer.analyze(intercepts))

    sev_order = {"critical": 0, "high": 1, "medium": 2, "low": 3}
    issues.sort(key=lambda i: sev_order.get(i.severity, 99))

    _, patches = apply_patches(intercepts, issues, model=resolved, apply=False)

    total_tokens = total_in + total_out
    total_cost = compute_cost(total_in, total_out, resolved)
    est_tokens = sum(p.tokens_saved for p in patches) or sum(i.estimated_saving_tokens for i in issues)
    est_usd = sum(p.cost_saved_usd for p in patches)
    est_pct = 100 * est_tokens / max(total_tokens, 1)

    return ContextReport(
        agent_name=agent_name,
        model=resolved,
        total_input_tokens=total_in,
        total_output_tokens=total_out,
        total_tokens=total_tokens,
        total_cost_usd=round(total_cost, 4),
        waste_score=_waste_score(total_tokens, est_tokens, issues),
        estimated_savings_tokens=est_tokens,
        estimated_savings_usd=round(est_usd, 4),
        estimated_savings_pct=round(est_pct, 2),
        nodes=nodes,
        issues=issues,
        patches_available=patches,
    )
