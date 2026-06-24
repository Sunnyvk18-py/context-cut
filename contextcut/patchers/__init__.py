"""Auto-patchers for ContextCut."""

from __future__ import annotations

import copy
import logging
import uuid
from typing import TYPE_CHECKING

from contextcut.models.report import LLMIntercept, PatchResult, WasteIssue
from contextcut.patchers.base import BasePatcher
from contextcut.patchers.context_deduplicator import ContextDeduplicator
from contextcut.patchers.history_pruner import HistoryPruner
from contextcut.patchers.system_prompt_cacher import SystemPromptCacher
from contextcut.patchers.tool_compressor import ToolCompressor
from contextcut.tokenizers.counter import UniversalTokenCounter

if TYPE_CHECKING:
    pass

logger = logging.getLogger(__name__)

PATCHERS: dict[str, BasePatcher] = {
    "history_bloat": HistoryPruner(),
    "tool_bloat": ToolCompressor(),
    "redundant_context": ContextDeduplicator(),
    "system_prompt_repeat": SystemPromptCacher(),
}

ISSUE_TO_PATCHER = {
    "history_bloat": "history_bloat",
    "tool_bloat": "tool_bloat",
    "redundant_context": "redundant_context",
    "system_prompt_repeat": "system_prompt_repeat",
}


def _total_tokens(intercepts: list[LLMIntercept]) -> int:
    return sum(i.input_tokens + i.output_tokens for i in intercepts)


def apply_patches(
    intercepts: list[LLMIntercept],
    issues: list[WasteIssue],
    *,
    model: str = "gpt-4o",
    apply: bool = False,
) -> tuple[list[LLMIntercept], list[PatchResult]]:
    """Return new intercept list and patch results. Original is never modified."""
    original = copy.deepcopy(intercepts)
    patched = copy.deepcopy(intercepts)
    results: list[PatchResult] = []
    counter = UniversalTokenCounter()

    for issue in issues:
        if not issue.auto_patchable:
            continue
        patcher_key = ISSUE_TO_PATCHER.get(issue.issue_type)
        if not patcher_key or patcher_key not in PATCHERS:
            continue

        before = _total_tokens(patched)
        if apply:
            patched = PATCHERS[patcher_key].patch(patched)
            for intercept in patched:
                intercept.input_tokens = counter.count_messages(
                    intercept.input_messages, intercept.model
                )
                intercept.output_tokens = counter.count(
                    intercept.output, intercept.model
                )
        after = _total_tokens(patched) if apply else before - issue.estimated_saving_tokens
        saved = max(0, before - after)

        from contextcut.tokenizers.pricing import compute_cost

        cost_saved = compute_cost(saved, 0, model)
        results.append(
            PatchResult(
                patch_id=str(uuid.uuid4())[:8],
                patcher_name=patcher_key,
                issue_id=issue.issue_id,
                tokens_before=before,
                tokens_after=after,
                tokens_saved=saved if apply else issue.estimated_saving_tokens,
                cost_saved_usd=round(cost_saved if apply else issue.estimated_saving_usd, 4),
                savings_pct=round(100 * saved / max(before, 1), 2),
                patch_applied=apply,
                patch_description=issue.fix_suggestion,
            )
        )

    return (patched if apply else original, results)
