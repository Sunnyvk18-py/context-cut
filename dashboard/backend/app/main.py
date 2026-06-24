"""FastAPI dashboard backend."""

from __future__ import annotations

from contextlib import asynccontextmanager
from typing import Any

from fastapi import Depends, FastAPI
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.compare import router as compare_router
from app.api.runs import router as runs_router
from app.api.stats import router as stats_router
from app.api.ws import router as ws_router
from app.database import get_session, init_db
from app.models.run import ProfiledRun


@asynccontextmanager
async def lifespan(app: FastAPI):
    await init_db()
    yield


app = FastAPI(title="ContextCut Dashboard", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(runs_router)
app.include_router(compare_router)
app.include_router(stats_router)
app.include_router(ws_router)


@app.get("/health")
async def health(session: AsyncSession = Depends(get_session)):
    result = await session.execute(select(func.count()).select_from(ProfiledRun))
    count = result.scalar() or 0
    return {"status": "ok", "runs_count": count, "db": "sqlite"}


@app.post("/api/ingest")
async def ingest(data: dict[str, Any], session: AsyncSession = Depends(get_session)):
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
        patches_json=data.get("patches_available", data.get("patches", [])),
    )
    session.add(run)
    await session.commit()
    return {"run_id": run.run_id}
