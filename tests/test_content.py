from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "services" / "api"))

from app.content.knowledge import all_concepts
from app.content.questions import generate_questions
from app.content.risks import RISKS
from app.experiments.importing import confounders, parse_import
from app.tutor.engine import detect_intent, teachback_score


def test_concept_graph_size_and_depths():
    cs = all_concepts()
    assert len(cs) >= 100
    for c in cs:
        assert c.get("school")
        assert c.get("engineer")
        assert c.get("research")
        assert c.get("analogy")


def test_risks_count():
    assert 15 <= len(RISKS) <= 25


def test_question_bank_size_and_sources():
    qs = generate_questions()
    assert len(qs) >= 500
    kinds = {}
    for q in qs:
        kinds[q["kind"]] = kinds.get(q["kind"], 0) + 1
        assert q.get("source")
        assert q.get("concept_id")
        assert q.get("stem")
    assert kinds.get("recall", 0) >= 50
    assert kinds.get("application", 0) >= 40
    assert kinds.get("troubleshoot", 0) >= 20
    assert kinds.get("compare", 0) >= 8
    assert kinds.get("notebook", 0) >= 10
    assert kinds.get("assessment", 0) >= 8


def test_no_inference_course_as_correct_answer():
    qs = generate_questions()
    for q in qs:
        if isinstance(q.get("answer"), int) and q.get("options"):
            ans = q["options"][q["answer"]]
            assert "KEDA" not in ans or "not" in q["stem"].lower()


def test_teachback_disagg_not_required():
    r = teachback_score("XGBoost builds trees sequentially to correct errors unlike random forests.", "xgboost")
    assert r["score"] > 0


def test_intent_quiz():
    assert detect_intent("quiz me on AUC") == "quiz"


def test_import_never_actual_from_sim_flag():
    parsed = parse_import("run.json", b'{"accuracy": 0.96, "auc": 0.99}')
    assert parsed["metrics"]["accuracy"] == 0.96


def test_confounders_gpu_count():
    w = confounders({"metadata": {"gpu_count": 1}, "metrics": {}}, {"metadata": {"gpu_count": 8}, "metrics": {}})
    assert any("gpu_count" in x for x in w)
