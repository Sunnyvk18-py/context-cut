"""Stats API."""

from __future__ import annotations

from collections import defaultdict
from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_session
from app.models.run import ProfiledRun

router = APIRouter(prefix="/api/stats", tags=["stats"])


@router.get("")
async def get_stats(session: AsyncSession = Depends(get_session)):
    result = await session.execute(select(ProfiledRun))
    runs = result.scalars().all()

    if not runs:
        return {
            "total_runs": 0,
            "total_tokens_analyzed": 0,
            "total_cost_analyzed_usd": 0.0,
            "total_savings_captured_usd": 0.0,
            "avg_waste_score": 0.0,
            "worst_issue_type": "none",
            "runs_by_model": {},
            "waste_trend": [],
        }

    total_tokens = sum(r.total_tokens for r in runs)
    total_cost = sum(r.total_cost_usd for r in runs)
    total_savings = sum(
        r.estimated_savings_usd for r in runs if r.patch_applied
    )
    avg_waste = sum(r.waste_score for r in runs) / len(runs)

    issue_counts: dict[str, int] = defaultdict(int)
    for run in runs:
        for issue in run.issues_json or []:
            issue_counts[issue.get("issue_type", "unknown")] += 1
    worst_issue = max(issue_counts, key=issue_counts.get) if issue_counts else "none"

    runs_by_model: dict[str, int] = defaultdict(int)
    for run in runs:
        runs_by_model[run.model] += 1

    cutoff = datetime.now(timezone.utc) - timedelta(days=30)
    daily: dict[str, list[int]] = defaultdict(list)
    for run in runs:
        if run.created_at.replace(tzinfo=timezone.utc) >= cutoff:
            day = run.created_at.strftime("%Y-%m-%d")
            daily[day].append(run.waste_score)

    waste_trend = [
        {"date": day, "avg_waste_score": sum(scores) / len(scores)}
        for day, scores in sorted(daily.items())
    ]

    return {
        "total_runs": len(runs),
        "total_tokens_analyzed": total_tokens,
        "total_cost_analyzed_usd": round(total_cost, 2),
        "total_savings_captured_usd": round(total_savings, 2),
        "avg_waste_score": round(avg_waste, 1),
        "worst_issue_type": worst_issue,
        "runs_by_model": dict(runs_by_model),
        "waste_trend": waste_trend,
    }
