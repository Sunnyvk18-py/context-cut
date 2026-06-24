"""Runs API routes."""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_session
from app.models.run import ProfiledRun

router = APIRouter(prefix="/api/runs", tags=["runs"])


def _run_to_dict(run: ProfiledRun) -> dict[str, Any]:
    return {
        "id": run.id,
        "run_id": run.run_id,
        "agent_name": run.agent_name,
        "model": run.model,
        "total_tokens": run.total_tokens,
        "total_cost_usd": run.total_cost_usd,
        "waste_score": run.waste_score,
        "estimated_savings_tokens": run.estimated_savings_tokens,
        "estimated_savings_usd": run.estimated_savings_usd,
        "nodes": run.nodes_json,
        "issues": run.issues_json,
        "patches": run.patches_json,
        "patch_applied": run.patch_applied,
        "patched_run_id": run.patched_run_id,
        "created_at": run.created_at.isoformat(),
    }


@router.post("")
async def create_run(data: dict[str, Any], session: AsyncSession = Depends(get_session)):
    run = ProfiledRun(
        run_id=data.get("run_id", "unknown"),
        agent_name=data.get("agent_name", "agent"),
        model=data.get("model", "unknown"),
        total_tokens=data.get("total_tokens", 0),
        total_cost_usd=data.get("total_cost_usd", 0.0),
        waste_score=data.get("waste_score", 0),
        estimated_savings_tokens=data.get("estimated_savings_tokens", 0),
        estimated_savings_usd=data.get("estimated_savings_usd", 0.0),
        nodes_json=data.get("nodes", []),
        issues_json=data.get("issues", []),
        patches_json=data.get("patches", []),
    )
    session.add(run)
    await session.commit()
    return {"run_id": run.run_id, "id": run.id}


@router.get("")
async def list_runs(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    model: str | None = None,
    waste_score_min: int | None = None,
    patch_applied: bool | None = None,
    session: AsyncSession = Depends(get_session),
):
    stmt = select(ProfiledRun).order_by(ProfiledRun.created_at.desc())
    if model:
        stmt = stmt.where(ProfiledRun.model == model)
    if waste_score_min is not None:
        stmt = stmt.where(ProfiledRun.waste_score >= waste_score_min)
    if patch_applied is not None:
        stmt = stmt.where(ProfiledRun.patch_applied == patch_applied)

    result = await session.execute(stmt)
    runs = result.scalars().all()
    start = (page - 1) * page_size
    page_runs = runs[start : start + page_size]
    return {"items": [_run_to_dict(r) for r in page_runs], "total": len(runs)}


@router.get("/{run_id}")
async def get_run(run_id: str, session: AsyncSession = Depends(get_session)):
    result = await session.execute(
        select(ProfiledRun).where(ProfiledRun.run_id == run_id)
    )
    run = result.scalar_one_or_none()
    if not run:
        raise HTTPException(404, "Run not found")
    return _run_to_dict(run)


@router.delete("/{run_id}")
async def delete_run(run_id: str, session: AsyncSession = Depends(get_session)):
    result = await session.execute(
        select(ProfiledRun).where(ProfiledRun.run_id == run_id)
    )
    run = result.scalar_one_or_none()
    if not run:
        raise HTTPException(404, "Run not found")
    await session.delete(run)
    await session.commit()
    return {"deleted": run_id}


@router.get("/{run_id}/issues")
async def get_issues(run_id: str, session: AsyncSession = Depends(get_session)):
    result = await session.execute(
        select(ProfiledRun).where(ProfiledRun.run_id == run_id)
    )
    run = result.scalar_one_or_none()
    if not run:
        raise HTTPException(404, "Run not found")
    issues = sorted(run.issues_json or [], key=lambda i: i.get("severity", ""))
    return {"issues": issues}


@router.get("/{run_id}/patches")
async def get_patches(run_id: str, session: AsyncSession = Depends(get_session)):
    result = await session.execute(
        select(ProfiledRun).where(ProfiledRun.run_id == run_id)
    )
    run = result.scalar_one_or_none()
    if not run:
        raise HTTPException(404, "Run not found")
    return {"patches": run.patches_json or []}


@router.post("/{run_id}/patch")
async def apply_patch(run_id: str, session: AsyncSession = Depends(get_session)):
    result = await session.execute(
        select(ProfiledRun).where(ProfiledRun.run_id == run_id)
    )
    run = result.scalar_one_or_none()
    if not run:
        raise HTTPException(404, "Run not found")

    from contextcut.models import ContextReport, LLMIntercept, WasteIssue
    from contextcut.patchers import apply_patches
    from contextcut.profiler import profile

    issues = [WasteIssue(**i) for i in (run.issues_json or [])]
    intercepts = [LLMIntercept(**i) for i in run.nodes_json if "input_messages" in i]
    if not intercepts:
        intercepts = [
            LLMIntercept(node_name=n.get("node_name", "unknown"), model=run.model)
            for n in (run.nodes_json or [])
        ]

    patched, _ = apply_patches(intercepts, issues, apply=True)
    after = profile(patched, agent_name=run.agent_name, model=run.model)

    patched_run = ProfiledRun(
        run_id=after.run_id,
        agent_name=after.agent_name,
        model=after.model,
        total_tokens=after.total_tokens,
        total_cost_usd=after.total_cost_usd,
        waste_score=after.waste_score,
        estimated_savings_tokens=after.estimated_savings_tokens,
        estimated_savings_usd=after.estimated_savings_usd,
        nodes_json=[n.model_dump() for n in after.nodes],
        issues_json=[i.model_dump() for i in after.issues],
        patches_json=[p.model_dump() for p in after.patches],
        patch_applied=True,
    )
    run.patch_applied = True
    run.patched_run_id = after.run_id
    session.add(patched_run)
    await session.commit()
    return {"patched_run_id": after.run_id, "tokens_saved": run.total_tokens - after.total_tokens}
