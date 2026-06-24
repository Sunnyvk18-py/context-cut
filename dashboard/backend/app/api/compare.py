"""Compare API."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.runs import _run_to_dict
from app.database import get_session
from app.models.run import ProfiledRun

router = APIRouter(prefix="/api/compare", tags=["compare"])


@router.get("")
async def compare_runs(
    before: str = Query(...),
    after: str = Query(...),
    session: AsyncSession = Depends(get_session),
):
    before_result = await session.execute(
        select(ProfiledRun).where(ProfiledRun.run_id == before)
    )
    after_result = await session.execute(
        select(ProfiledRun).where(ProfiledRun.run_id == after)
    )
    before_run = before_result.scalar_one_or_none()
    after_run = after_result.scalar_one_or_none()
    if not before_run or not after_run:
        raise HTTPException(404, "One or both runs not found")

    tokens_saved = before_run.total_tokens - after_run.total_tokens
    cost_saved = before_run.total_cost_usd - after_run.total_cost_usd
    savings_pct = 100 * tokens_saved / max(before_run.total_tokens, 1)
    waste_improvement = before_run.waste_score - after_run.waste_score

    before_issues = {i.get("issue_type") for i in (before_run.issues_json or [])}
    after_issues = {i.get("issue_type") for i in (after_run.issues_json or [])}
    issues_resolved = list(before_issues - after_issues)

    before_nodes = {n.get("node_name"): n for n in (before_run.nodes_json or [])}
    after_nodes = {n.get("node_name"): n for n in (after_run.nodes_json or [])}
    node_diff = []
    for name in set(before_nodes) | set(after_nodes):
        bt = before_nodes.get(name, {}).get("input_tokens", 0)
        at = after_nodes.get(name, {}).get("input_tokens", 0)
        node_diff.append({"node": name, "before_tokens": bt, "after_tokens": at, "diff": bt - at})

    return {
        "before": _run_to_dict(before_run),
        "after": _run_to_dict(after_run),
        "tokens_saved": tokens_saved,
        "cost_saved_usd": round(cost_saved, 4),
        "savings_pct": round(savings_pct, 2),
        "waste_score_improvement": waste_improvement,
        "issues_resolved": issues_resolved,
        "node_diff": node_diff,
    }
