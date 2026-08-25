from __future__ import annotations

import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "services" / "api"))
sys.path.insert(0, str(ROOT / "services" / "twin-engine"))

from app.main import app  # noqa: E402


@pytest.fixture(scope="module")
def client():
    with TestClient(app) as c:
        yield c


def test_health(client):
    r = client.get("/health")
    assert r.status_code == 200
    assert r.json()["ok"] is True


def test_provider_picker(client):
    r = client.get("/api/v1/providers/status")
    assert r.status_code == 200
    body = r.json()
    assert "ask" in body
    assert any(t["id"] == "demo" for t in body["tutors"])


def test_configure_demo(client):
    r = client.post(
        "/api/v1/providers/configure",
        json={"tutor_provider": "demo", "voice_provider": "none", "research_mode": False},
    )
    assert r.status_code == 200
    assert r.json()["ok"] is True


def test_home_and_nav_data(client):
    r = client.get("/api/v1/home")
    assert r.status_code == 200
    assert "today_plan" in r.json()


def test_concepts_and_graph(client):
    r = client.get("/api/v1/concepts")
    assert r.status_code == 200
    assert len(r.json()) >= 20
    g = client.get("/api/v1/graph")
    assert g.status_code == 200
    assert len(g.json()["nodes"]) >= 20


def test_notebooks_not_placeholder(client):
    r = client.get("/api/v1/notebooks")
    assert r.status_code == 200
    nbs = r.json()
    assert len(nbs) >= 4
    detail = client.get(f"/api/v1/notebooks/{nbs[0]['id']}")
    assert detail.status_code == 200
    cells = detail.json()["cells"]
    assert len(cells) > 10
    assert cells[0]["locator"]["source_type"] == "notebook"
    assert cells[0]["pedagogy"]["blocked_execution"] is True


def test_sources_have_spans(client):
    r = client.get("/api/v1/sources")
    assert len(r.json()) >= 4
    sid = r.json()[0]["id"]
    d = client.get(f"/api/v1/sources/{sid}")
    assert len(d.json()["spans"]) >= 1


def test_search(client):
    r = client.post("/api/v1/search", json={"q": "gpu_hist XGBoost"})
    assert r.status_code == 200
    assert isinstance(r.json()["hits"], list)


def test_tutor_course_mode_demo(client):
    r = client.post("/api/v1/tutor/chat", json={"message": "Explain KV cache in Dynamo"})
    assert r.status_code == 200
    assert r.json()["provider_used"] in ("demo", "openai", "nvidia_nim")
    assert r.json()["citations"] is not None


def test_twin_simulated(client):
    r = client.post("/api/v1/twins/class-imbalance/run", json={"params": {"anomaly_rate": 0.01}})
    assert r.status_code == 200
    assert r.json()["evidence_type"] == "SIMULATED_RESULT"


def test_diagnostic_and_attempt(client):
    d = client.get("/api/v1/practice/diagnostic")
    assert d.status_code == 200
    q = d.json()["questions"][0]
    a = client.post("/api/v1/practice/attempt", json={"question_id": q["id"], "response": 0})
    assert a.status_code == 200
    assert "correct" in a.json()


def test_import_actual_run(client):
    r = client.post(
        "/api/v1/experiments/import",
        files={"file": ("aiperf.json", b'{"accuracy": 0.97, "auc": 0.991, "gpu_count": 1}', "application/json")},
    )
    assert r.status_code == 200
    assert r.json()["evidence_type"] == "ACTUAL_RUN"


def test_integrity(client):
    r = client.get("/api/v1/integrity")
    assert r.json()["questions_with_source"] >= 100


def test_teachback(client):
    r = client.post(
        "/api/v1/tutor/teachback",
        json={
            "concept_id": "xgboost",
            "transcript": "Gradient boosted trees added sequentially to correct residuals with regularization.",
        },
    )
    assert r.status_code == 200
    assert "score" in r.json()
