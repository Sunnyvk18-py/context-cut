"""ProfiledRun ORM model."""

from __future__ import annotations

import uuid
from datetime import datetime, timezone

from sqlalchemy import JSON, Boolean, DateTime, Float, Integer, String
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base


class ProfiledRun(Base):
    __tablename__ = "profiled_runs"

    id: Mapped[str] = mapped_column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    run_id: Mapped[str] = mapped_column(String, unique=True, index=True)
    agent_name: Mapped[str] = mapped_column(String)
    model: Mapped[str] = mapped_column(String)
    total_tokens: Mapped[int] = mapped_column(Integer)
    total_cost_usd: Mapped[float] = mapped_column(Float)
    waste_score: Mapped[int] = mapped_column(Integer)
    estimated_savings_tokens: Mapped[int] = mapped_column(Integer)
    estimated_savings_usd: Mapped[float] = mapped_column(Float)
    nodes_json: Mapped[dict] = mapped_column(JSON)
    issues_json: Mapped[dict] = mapped_column(JSON)
    patches_json: Mapped[dict] = mapped_column(JSON)
    patch_applied: Mapped[bool] = mapped_column(Boolean, default=False)
    patched_run_id: Mapped[str | None] = mapped_column(String, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime, default=lambda: datetime.now(timezone.utc)
    )
