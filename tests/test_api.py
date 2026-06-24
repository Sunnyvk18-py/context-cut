import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "dashboard" / "backend"))

import pytest

pytest.importorskip("fastapi")

from fastapi.testclient import TestClient


@pytest.fixture
def client():
    from app.main import app

    with TestClient(app) as c:
        yield c


def test_health(client):
    r = client.get("/health")
    assert r.status_code == 200
    assert r.json()["status"] == "ok"


def test_ingest(client):
    import uuid

    payload = {
        "run_id": str(uuid.uuid4())[:8],
        "agent_name": "test",
        "model": "mock",
        "total_tokens": 1000,
        "total_cost_usd": 0.01,
        "waste_score": 50,
        "estimated_savings_tokens": 200,
        "estimated_savings_usd": 0.002,
        "nodes": [],
        "issues": [],
        "patches_available": [],
    }
    r = client.post("/api/ingest", json=payload)
    assert r.status_code == 200
