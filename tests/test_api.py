from __future__ import annotations

import os
import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "services" / "api"))
sys.path.insert(0, str(ROOT / "services" / "twin-engine"))

from app.db.models import Base
from app.ingest.pipeline import ingest_all
from app.main import app


@pytest.fixture(scope="module")
def client():
    with TestClient(app) as c:
        yield c


def test_health(client):
    r = client.get("/health")
    assert r.status_code == 200
    assert r.json()["ok"] is True


def test_setup_zero_key(client):
    r = client.get("/api/setup")
    assert r.status_code == 200
    body = r.json()
    assert body["demo_ok"] is True
    assert body["zero_key_core"] is True
    assert "disclaimer" in body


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
    r = client.get("/api/concepts")
    assert r.status_code == 200
    assert len(r.json()) >= 100
    g = client.get("/api/graph")
    assert g.status_code == 200
    assert len(g.json()["nodes"]) >= 100
    one = client.get(f"/api/concepts/{r.json()[0]['id']}")
    assert one.status_code == 200
    assert one.json().get("analogy") is not None
    assert one.json().get("school")


def test_notebooks_not_placeholder(client):
    r = client.get("/api/notebooks")
    assert r.status_code == 200
    nbs = r.json()
    assert len(nbs) >= 4
    assert isinstance(nbs[0]["id"], str)
    assert len(nbs[0]["id"]) == 40
    detail = client.get(f"/api/notebooks/{nbs[0]['id']}")
    assert detail.status_code == 200
    cells = detail.json()["cells"]
    assert len(cells) > 10
    assert cells[0]["locator"]["source_type"] == "notebook"
    assert cells[0]["pedagogy"]["blocked_execution"] is True
    assert cells[0]["never_execute"] is True
    assert "business" in cells[0]["insight"]


def test_notebook_ids_stable_across_two_fresh_dbs(tmp_path):
    from app.config import settings
    from app.ingest import pipeline as pl

    ids = []
    for i in range(2):
        db_path = tmp_path / f"fresh{i}.db"
        engine = create_engine(f"sqlite:///{db_path}", connect_args={"check_same_thread": False})
        Base.metadata.create_all(engine)
        Session = sessionmaker(bind=engine)
        db = Session()
        ingest_all(db)
        from app.db.models import Notebook

        rows = db.query(Notebook).order_by(Notebook.file).all()
        ids.append([(n.sid, n.file) for n in rows])
        db.close()
    assert ids[0] == ids[1]
    assert all(len(s) == 40 for s, _ in ids[0])


def test_name_based_lookup(client):
    r = client.get("/api/notebooks/Assessment.ipynb")
    assert r.status_code == 200
    assert r.json()["file"].startswith("Assessment")
    lab = client.get("/api/notebooks/Lab1")
    assert lab.status_code == 200
    assert "XGBoost" in lab.json()["file"] or "Lab1" in lab.json()["file"]


def test_stale_id_explains(client):
    r = client.get("/api/notebooks/not-a-real-notebook")
    assert r.status_code == 404
    assert "stale" in r.json()["detail"].lower() or "sha1" in r.json()["detail"].lower()


def test_walkthrough_simple_and_expert(client):
    nbs = client.get("/api/notebooks").json()
    nid = nbs[0]["id"]
    simple = client.get(f"/api/notebooks/{nid}/walkthrough")
    assert simple.status_code == 200
    assert simple.json()["depth"] == "simple"
    expert = client.get(f"/api/notebooks/{nid}/walkthrough?depth=expert")
    assert expert.status_code == 200
    assert expert.json()["depth"] == "expert"
    assert [s["kind"] for s in simple.json()["steps"]] == [s["kind"] for s in expert.json()["steps"]]


def test_every_notebook_walkthrough(client):
    for row in client.get("/api/notebooks").json():
        w = client.get(f"/api/v1/notebooks/{row['file']}/walkthrough?depth=simple")
        assert w.status_code == 200, row
        assert w.json()["steps"][0]["kind"] == "big_idea"
        assert w.json()["n_stages"] >= 3


def test_sources_have_spans(client):
    r = client.get("/api/sources")
    assert len(r.json()) >= 4
    sid = r.json()[0]["id"]
    d = client.get(f"/api/sources/{sid}")
    assert len(d.json()["spans"]) >= 1
    span_id = d.json()["spans"][0]["id"]
    sp = client.get(f"/api/spans/{span_id}")
    assert sp.status_code == 200
    assert len(sp.json()["id"]) == 40


def test_search_get_and_post(client):
    r = client.get("/api/search", params={"q": "gpu_hist XGBoost"})
    assert r.status_code == 200
    assert isinstance(r.json()["hits"], list)
    r2 = client.post("/api/search", json={"q": "autoencoder reconstruction"})
    assert r2.status_code == 200


def test_risks(client):
    r = client.get("/api/risks")
    assert r.status_code == 200
    assert 15 <= len(r.json()) <= 25


def test_lessons(client):
    r = client.get("/api/lessons")
    assert len(r.json()) >= 8
    one = client.get(f"/api/lessons/{r.json()[0]['id']}")
    assert one.status_code == 200


def test_tutor_course_mode_demo(client):
    r = client.post("/api/v1/tutor/chat", json={"message": "Explain KV cache in Dynamo"})
    assert r.status_code == 200
    assert r.json()["provider_used"] in ("demo", "openai", "nvidia_nim")
    assert r.json()["citations"] is not None


def test_tutor_session_sse(client):
    s = client.post("/api/tutor/sessions", json={"mode": "course", "provider": "demo"})
    assert s.status_code == 200
    sid = s.json()["id"]
    r = client.post(f"/api/tutor/sessions/{sid}/messages", json={"message": "What is an autoencoder in this course?"})
    assert r.status_code == 200
    assert "data:" in r.text


def test_twin_simulated(client):
    r = client.post("/api/twins/class-imbalance/run", json={"params": {"anomaly_rate": 0.01}, "predicted": "accuracy stays high"})
    assert r.status_code == 200
    assert r.json()["evidence_type"] == "SIMULATED_RESULT"


def test_incident_and_radar_twins(client):
    twins = {t["id"] for t in client.get("/api/twins").json()}
    assert "incident-soc" in twins
    assert "risk-radar" in twins
    pred = client.post("/api/twins/incident-soc/predictions", json={"predicted": "accuracy-trap", "prompt": "commit"})
    assert pred.status_code == 200
    hidden = client.post("/api/twins/incident-soc/run", json={"params": {"incident_id": 1, "committed": False}})
    assert hidden.json()["labels"]["ground_truth"] == "WITHHELD"


def test_diagnostic_and_attempt(client):
    d = client.get("/api/v1/practice/diagnostic")
    assert d.status_code == 200
    q = d.json()["questions"][0]
    a = client.post("/api/v1/practice/attempt", json={"question_id": q["id"], "response": 0})
    assert a.status_code == 200
    assert "correct" in a.json()


def test_learning_aliases(client):
    assert client.get("/api/learning/diagnostics").status_code == 200
    assert client.get("/api/learning/reviews/due").status_code == 200
    assert client.get("/api/learning/mastery").status_code == 200
    assert len(client.get("/api/learning/misconceptions").json()) >= 15


def test_import_actual_run(client):
    r = client.post(
        "/api/experiments/import",
        files={"file": ("aiperf.json", b'{"accuracy": 0.97, "auc": 0.991, "gpu_count": 1}', "application/json")},
    )
    assert r.status_code == 200
    assert r.json()["evidence_type"] == "ACTUAL_RUN"


def test_integrity(client):
    r = client.get("/api/v1/integrity")
    assert r.json()["questions_with_source"] >= 100
    assert r.json()["concepts"] >= 100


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


def test_voice_status_and_tts_clip_false(client):
    st = client.get("/api/voice/status")
    assert st.status_code == 200
    assert "clip_contract" in st.json()
    long_text = "reconstruction " * 80
    r = client.post("/api/voice/tts", json={"text": long_text, "provider": "none", "clip": False})
    assert r.status_code == 200
    assert r.json().get("clip") is False
    assert r.json().get("chars") == len(long_text) or r.json().get("source_chars") == len(long_text)
    stt = client.post("/api/voice/stt", json={"audio_b64": "", "provider": "none"})
    assert stt.status_code == 200


@pytest.mark.parametrize("tid", [
    "feature-pipeline",
    "class-imbalance",
    "xgboost-gpu",
    "autoencoder",
    "threshold-roc",
    "gan-training",
    "gan-detector",
    "method-compare",
    "latent-clusters",
    "assessment-arena",
    "incident-soc",
    "risk-radar",
])
def test_each_twin_endpoint(client, tid):
    r = client.post(f"/api/twins/{tid}/run", json={"params": {}, "predicted": "directional guess"})
    assert r.status_code == 200
    assert r.json()["evidence_type"] == "SIMULATED_RESULT"


def test_source_by_filename(client):
    r = client.get("/api/sources/Lab1-Presentation.pptx")
    assert r.status_code == 200
    assert r.json()["file"].endswith(".pptx")


def test_v1_and_api_notebook_ids_match(client):
    a = client.get("/api/notebooks").json()
    b = client.get("/api/v1/notebooks").json()
    assert {x["id"] for x in a} == {x["id"] for x in b}


@pytest.mark.parametrize("path", [
    "/api/setup",
    "/api/voice/status",
    "/api/risks",
    "/api/lessons",
    "/api/concepts",
    "/api/twins",
    "/api/sources",
    "/api/notebooks",
    "/api/graph",
    "/api/learning/diagnostics",
    "/api/learning/mastery",
    "/api/learning/reviews/due",
    "/api/learning/misconceptions",
    "/health",
    "/api/v1/integrity",
    "/api/v1/home",
    "/api/v1/cost",
    "/api/v1/progress",
    "/api/v1/misconceptions",
    "/api/v1/review/due",
])
def test_get_surface_ok(client, path):
    r = client.get(path)
    assert r.status_code == 200, path
