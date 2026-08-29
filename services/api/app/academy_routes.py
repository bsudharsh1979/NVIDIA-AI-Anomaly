"""Public /api surface (aliases + walkthrough, voice contract, setup, risks)."""

from __future__ import annotations

import json
from typing import Any

from fastapi import APIRouter, Depends, File, HTTPException, Query, UploadFile
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from twin_engine import PRESETS, SUGGESTIONS, TWIN_META, TwinControls, meta_for, run_twin
from twin_engine.state import EvidenceType

from app.config import settings
from app.content.knowledge import LESSONS, all_concepts
from app.content.risks import RISKS
from app.content.walkthrough import build_walkthrough
from app.db.models import (
    Concept,
    ConceptEdge,
    Experiment,
    LearnerPrediction,
    MasteryState,
    Misconception,
    Notebook,
    NotebookCell,
    ProviderTrace,
    Question,
    QuestionAttempt,
    SourceArtifact,
    SourceSpan,
    TutorMessage,
    TutorSession,
    TwinRun,
    User,
)
from app.db.session import get_db
from app.experiments.importing import confounders, explain_experiment, parse_import
from app.learning.mastery import apply_evidence, get_mastery, heatmap, utcnow
from app.providers.llm import provider_from_id
from app.providers.research import PerplexityResearchProvider
from app.providers.voice import voice_from_id
from app.resolve import resolve_notebook, resolve_source, resolve_span
from app.retrieval.search import search_spans
from app.tutor.engine import answer as tutor_answer

router = APIRouter()


def current_user(db: Session = Depends(get_db)) -> User:
    u = db.query(User).filter_by(handle="learner").one_or_none()
    if not u:
        u = User(handle="learner", display_name="Learner")
        db.add(u)
        db.commit()
        db.refresh(u)
    return u


def _nb_public(n: Notebook, cell_count: int | None = None) -> dict:
    return {
        "id": n.sid,
        "pk": n.id,
        "file": n.file,
        "title": n.title,
        "order": n.order_index,
        "overview": n.overview,
        "cells": cell_count if cell_count is not None else len(n.cells or []),
    }


def _art_public(a: SourceArtifact) -> dict:
    return {"id": a.sid, "pk": a.id, "type": a.source_type, "file": a.file, "title": a.title, "sha256": a.content_sha256}


def _cell_payload(n: Notebook, c: NotebookCell) -> dict:
    ped = c.pedagogy or {}
    return {
        "index": c.cell_index,
        "type": c.cell_type,
        "source": c.source,
        "outputs": c.outputs,
        "execution_count": c.execution_count,
        "pedagogy": ped,
        "insight": {
            "plain": ped.get("plain") or ped.get("plain_english"),
            "why": ped.get("why") or ped.get("why_this_exists"),
            "business": ped.get("business") or ped.get("business_impact"),
            "should": ped.get("should") or ped.get("what_should_happen"),
            "verify": ped.get("verify") or ped.get("how_to_verify"),
            "failure": ped.get("failure") or ped.get("common_failure"),
        },
        "locator": {"source_type": "notebook", "file": n.file, "cell_index": c.cell_index},
        "output_evidence": "EXPECTED_RESULT" if c.outputs else None,
        "never_execute": True,
    }


@router.get("/sources")
def sources(db: Session = Depends(get_db)) -> list[dict]:
    return [_art_public(a) for a in db.query(SourceArtifact).all()]


@router.get("/sources/{sid}")
def source_detail(sid: str, db: Session = Depends(get_db)) -> dict:
    a = resolve_source(db, sid)
    spans = db.query(SourceSpan).filter_by(artifact_id=a.id).all()
    return {
        **_art_public(a),
        "spans": [
            {
                "id": s.sid,
                "locator": s.locator,
                "heading": s.heading,
                "text": s.text,
                "evidence_type": s.evidence_type,
                "cell_type": s.cell_type,
            }
            for s in spans
        ],
    }


@router.get("/spans/{sid}")
def span_detail(sid: str, db: Session = Depends(get_db)) -> dict:
    s = resolve_span(db, sid)
    return {
        "id": s.sid,
        "artifact_id": s.artifact.sid if s.artifact else None,
        "locator": s.locator,
        "heading": s.heading,
        "text": s.text,
        "evidence_type": s.evidence_type,
        "cell_type": s.cell_type,
    }


@router.get("/notebooks")
def notebooks(db: Session = Depends(get_db)) -> list[dict]:
    rows = db.query(Notebook).order_by(Notebook.order_index).all()
    return [_nb_public(n, len(n.cells or [])) for n in rows]


@router.get("/notebooks/{nid}")
def notebook(nid: str, db: Session = Depends(get_db), user: User = Depends(current_user)) -> dict:
    n = resolve_notebook(db, nid)
    cells = db.query(NotebookCell).filter_by(notebook_id=n.id).order_by(NotebookCell.cell_index).all()
    cid = "kdd99" if n.order_index == 1 else "autoencoder" if n.order_index == 2 else "gan" if n.order_index == 3 else "nsl-kdd"
    apply_evidence(db, user.id, cid, "viewed", True)
    db.commit()
    return {**_nb_public(n, len(cells)), "cells": [_cell_payload(n, c) for c in cells]}


@router.get("/notebooks/{nid}/walkthrough")
def notebook_walkthrough(
    nid: str,
    depth: str = Query("simple"),
    db: Session = Depends(get_db),
) -> dict:
    n = resolve_notebook(db, nid)
    n_cells = db.query(NotebookCell).filter_by(notebook_id=n.id).count()
    payload = build_walkthrough(n.file, n_cells, depth)
    payload["id"] = n.sid
    payload["file"] = n.file
    return payload


@router.get("/twins")
def twins() -> list[dict]:
    out = []
    for m in TWIN_META:
        item = dict(m)
        item["presets"] = PRESETS[m["id"]]
        item["suggestions"] = SUGGESTIONS.get(m["id"], [])
        item["evidence_type"] = EvidenceType.SIMULATED_RESULT.value
        out.append(item)
    return out


class TwinBody(BaseModel):
    params: dict[str, Any] = Field(default_factory=dict)
    predicted: Any | None = None


class PredictBody(BaseModel):
    prompt: str = ""
    predicted: Any
    params: dict[str, Any] = Field(default_factory=dict)


@router.post("/twins/{tid}/predictions")
def twin_predict(tid: str, body: PredictBody, db: Session = Depends(get_db), user: User = Depends(current_user)) -> dict:
    if tid not in PRESETS:
        raise HTTPException(404, "unknown twin")
    row = LearnerPrediction(user_id=user.id, twin_id=tid, prompt=body.prompt or meta_for(tid).get("predict_prompt") or "", predicted=body.predicted)
    db.add(row)
    apply_evidence(db, user.id, "predict-gate", "predict", True)
    db.commit()
    return {"id": row.id, "twin_id": tid, "predicted": body.predicted, "gate": "predict-before-run"}


@router.get("/twins/{tid}/predictions")
def twin_predictions(tid: str, db: Session = Depends(get_db), user: User = Depends(current_user)) -> list[dict]:
    rows = db.query(LearnerPrediction).filter_by(user_id=user.id, twin_id=tid).order_by(LearnerPrediction.id.desc()).limit(20).all()
    return [{"id": r.id, "predicted": r.predicted, "observed": r.observed, "prompt": r.prompt} for r in rows]


@router.post("/twins/{tid}/run")
def twin_run(tid: str, body: TwinBody, db: Session = Depends(get_db), user: User = Depends(current_user)) -> dict:
    if tid not in PRESETS:
        raise HTTPException(404, "unknown twin")
    params = {**PRESETS[tid], **(body.params or {})}
    state = run_twin(TwinControls(scenario=tid, params=params))  # type: ignore[arg-type]
    payload = json.loads(state.model_dump_json())
    db.add(TwinRun(user_id=user.id, twin_id=tid, controls=params, state=payload, evidence_type=state.evidence_type.value))
    if body.predicted is not None:
        db.add(LearnerPrediction(user_id=user.id, twin_id=tid, prompt="pre-run prediction", predicted=body.predicted, observed=payload.get("metrics")))
        apply_evidence(db, user.id, "evidence-types", "predict", True)
    apply_evidence(db, user.id, "evidence-types", "apply", True)
    db.commit()
    return payload


@router.get("/concepts")
def list_concepts(db: Session = Depends(get_db)) -> list[dict]:
    return [
        {
            "id": c.id,
            "name": c.name,
            "summary": c.summary,
            "tags": c.tags,
            "twin_id": c.twin_id,
            "sources": c.sources,
            "analogy": c.analogy,
        }
        for c in db.query(Concept).all()
    ]


@router.get("/concepts/{cid}")
def get_concept(cid: str, db: Session = Depends(get_db), user: User = Depends(current_user)) -> dict:
    c = db.get(Concept, cid)
    if not c:
        raise HTTPException(404, "unknown concept")
    edges = db.query(ConceptEdge).filter((ConceptEdge.src == cid) | (ConceptEdge.dst == cid)).all()
    m = db.query(Misconception).all()
    ms = get_mastery(db, user.id, cid)
    apply_evidence(db, user.id, cid, "viewed", True)
    db.commit()
    return {
        "id": c.id,
        "name": c.name,
        "summary": c.summary,
        "school": c.school,
        "engineer": c.engineer,
        "research": c.research,
        "analogy": c.analogy,
        "twin_id": c.twin_id,
        "sources": c.sources,
        "tags": c.tags,
        "edges": [{"src": e.src, "dst": e.dst, "rel": e.rel} for e in edges],
        "misconceptions": [
            {"id": x.id, "pair": x.pair, "belief": x.belief, "distinction": x.distinction, "remediation": x.remediation, "sources": x.sources}
            for x in m
            if cid in x.pair.replace(" vs ", " ").split() or cid in x.id
        ][:8],
        "mastery": {"score": ms.score, "confidence": ms.confidence, "attempts": ms.attempts},
    }


@router.get("/lessons")
def lessons() -> list[dict]:
    return LESSONS


@router.get("/lessons/{lid}")
def lesson(lid: str) -> dict:
    item = next((l for l in LESSONS if l["id"] == lid or l["slug"] == lid), None)
    if not item:
        raise HTTPException(404, "unknown lesson")
    return item


@router.get("/risks")
def risks() -> list[dict]:
    return RISKS


@router.get("/search")
def search_get(q: str, k: int = 8, source_type: str | None = None, db: Session = Depends(get_db)) -> dict:
    return {"hits": search_spans(db, q, k=k, source_type=source_type)}


class SearchBody(BaseModel):
    q: str
    k: int = 8
    source_type: str | None = None


@router.post("/search")
def search_post(body: SearchBody, db: Session = Depends(get_db)) -> dict:
    return {"hits": search_spans(db, body.q, k=body.k, source_type=body.source_type)}


class SessionBody(BaseModel):
    mode: str = "course"
    provider: str = "auto"


@router.post("/tutor/sessions")
def tutor_session(body: SessionBody, db: Session = Depends(get_db), user: User = Depends(current_user)) -> dict:
    mode = body.mode if body.mode in ("course", "research") else "course"
    provider = body.provider
    if provider in ("auto", "nim"):
        provider = "nvidia_nim" if provider == "nim" or (provider == "auto" and settings.nvidia_api_key) else user.tutor_provider
    if provider == "auto":
        provider = user.tutor_provider or "demo"
    sess = TutorSession(user_id=user.id, mode=mode, provider=provider)
    db.add(sess)
    db.commit()
    db.refresh(sess)
    return {"id": sess.id, "mode": sess.mode, "provider": sess.provider}


class ChatIn(BaseModel):
    message: str
    depth: str | None = None
    provider: str | None = None


@router.post("/tutor/sessions/{sid}/messages")
def tutor_message(sid: int, body: ChatIn, db: Session = Depends(get_db), user: User = Depends(current_user)) -> StreamingResponse:
    sess = db.get(TutorSession, sid)
    if not sess:
        raise HTTPException(404, "unknown session")
    history = [{"role": m.role, "content": m.content} for m in sess.messages]
    depth = body.depth or user.explanation_depth
    provider = body.provider or sess.provider or user.tutor_provider
    if provider in ("auto", "nim"):
        provider = "nvidia_nim" if settings.nvidia_api_key else "demo"
    result = tutor_answer(db, user, body.message, sess.mode, depth, provider, history)
    db.add(TutorMessage(session_id=sess.id, role="user", content=body.message, evidence_type="COURSE_SOURCE"))
    db.add(
        TutorMessage(
            session_id=sess.id,
            role="assistant",
            content=result["text"],
            citations=result.get("citations") or [],
            evidence_type=result.get("evidence_type") or "TUTOR_INTERPRETATION",
            telemetry=result.get("telemetry") or {},
        )
    )
    tel = result.get("telemetry") or {}
    db.add(
        ProviderTrace(
            provider=tel.get("provider") or provider,
            model=tel.get("model") or "",
            feature="tutor",
            input_tokens=int(tel.get("input_tokens") or 0),
            output_tokens=int(tel.get("output_tokens") or 0),
            latency_ms=float(tel.get("latency_ms") or 0),
        )
    )
    db.commit()

    def gen():
        text = result["text"]
        chunk = 80
        for i in range(0, len(text), chunk):
            yield f"data: {json.dumps({'delta': text[i : i + chunk]})}\n\n"
        yield f"data: {json.dumps({'done': True, 'result': result})}\n\n"

    return StreamingResponse(gen(), media_type="text/event-stream")


@router.get("/learning/reviews/due")
def reviews_due(db: Session = Depends(get_db), user: User = Depends(current_user)) -> dict:
    from datetime import datetime

    from app.db.models import ReviewItem

    rows = db.query(ReviewItem).filter(ReviewItem.user_id == user.id, ReviewItem.due <= utcnow()).limit(40).all()
    cards = []
    for r in rows:
        q = db.get(Question, r.question_id) if r.question_id else None
        if q:
            cards.append(
                {
                    "id": q.id,
                    "kind": q.kind,
                    "concept_id": q.concept_id,
                    "stem": q.stem,
                    "options": q.options,
                    "source": q.source,
                }
            )
    return {"due": cards, "count": len(cards)}


@router.get("/learning/diagnostics")
def diagnostics(db: Session = Depends(get_db)) -> dict:
    wanted = [
        "anomaly",
        "kdd99",
        "class-imbalance",
        "xgboost",
        "gpu-hist",
        "accuracy",
        "auc-roc",
        "autoencoder",
        "reconstruction-error",
        "threshold",
        "gan",
        "nsl-kdd",
        "assessment-gates",
    ]
    items = []
    for cid in wanted:
        row = db.query(Question).filter(Question.concept_id == cid, Question.kind == "recall").first()
        if row:
            items.append({"id": row.id, "stem": row.stem, "options": row.options, "concept_id": row.concept_id, "kind": row.kind, "source": row.source})
    return {"questions": items, "title": "Adaptive diagnostic"}


@router.get("/learning/mastery")
def mastery_dash(db: Session = Depends(get_db), user: User = Depends(current_user)) -> dict:
    return {"heatmap": heatmap(db, user.id), "attempts": db.query(QuestionAttempt).filter_by(user_id=user.id).count()}


@router.get("/learning/misconceptions")
def learning_misconceptions(db: Session = Depends(get_db)) -> list[dict]:
    return [
        {"id": m.id, "pair": m.pair, "belief": m.belief, "distinction": m.distinction, "remediation": m.remediation, "sources": m.sources}
        for m in db.query(Misconception).all()
    ]


class VoiceTTS(BaseModel):
    text: str
    provider: str | None = "auto"
    language: str | None = "en"
    clip: bool = False


@router.post("/voice/tts")
def voice_tts(body: VoiceTTS, user: User = Depends(current_user)) -> dict:
    v = voice_from_id(body.provider or user.voice_provider or "auto")
    try:
        out = v.tts(body.text, clip=body.clip, language=body.language or "en")
        out["clip"] = body.clip
        if body.clip is False and "chars" in out:
            out["truncated"] = False
            out["source_chars"] = len(body.text)
        return out
    except Exception as e:
        return {"audio_b64": None, "detail": str(e)[:200], "status": "offline", "clip": body.clip, "chars": len(body.text)}


class VoiceSTT(BaseModel):
    audio_b64: str = ""
    language: str | None = "en"
    provider: str | None = "auto"


@router.post("/voice/stt")
def voice_stt(body: VoiceSTT) -> dict:
    v = voice_from_id(body.provider or "auto")
    return v.transcribe(body.audio_b64, language=body.language or "en")


@router.get("/voice/status")
def voice_status() -> dict:
    return {
        "providers": [voice_from_id(p).health() for p in ("none", "elevenlabs", "sarvam", "auto")],
        "clip_contract": "clip=false must never shorten text",
        "narration": {"stability": 0.55, "speed": 0.93},
    }


@router.post("/experiments/import")
async def import_exp(file: UploadFile = File(...), db: Session = Depends(get_db), user: User = Depends(current_user)) -> dict:
    raw = await file.read()
    if len(raw) > 5_000_000:
        raise HTTPException(400, "File too large")
    parsed = parse_import(file.filename or "upload.bin", raw)
    exp = Experiment(
        user_id=user.id,
        name=file.filename or "import",
        kind=parsed["kind"],
        metadata_={"filename": file.filename},
        raw=parsed["raw"],
        metrics=parsed["metrics"],
        evidence_type="ACTUAL_RUN",
    )
    db.add(exp)
    db.commit()
    db.refresh(exp)
    return {"id": exp.id, "evidence_type": "ACTUAL_RUN", "metrics": exp.metrics, "kind": exp.kind, "explainer": explain_experiment({"metrics": exp.metrics})}


@router.get("/setup")
def setup() -> dict:
    tutors = {p: provider_from_id(p).health() for p in ("demo", "openai", "nvidia_nim")}
    voices = {p: voice_from_id(p).health() for p in ("none", "elevenlabs", "sarvam")}
    research = PerplexityResearchProvider().health()
    return {
        "demo_ok": True,
        "zero_key_core": True,
        "database": settings.database_url.split("://")[0],
        "keys": {
            "openai": bool(settings.openai_api_key),
            "nim": bool(settings.nvidia_api_key),
            "elevenlabs": bool(settings.elevenlabs_api_key),
            "sarvam": bool(settings.sarvam_api_key),
            "perplexity": bool(settings.perplexity_api_key),
        },
        "tutors": tutors,
        "voices": voices,
        "research": research,
        "disclaimer": "Not affiliated with or endorsed by NVIDIA. Course materials are bring-your-own personal-use DLI content.",
        "go_live": [
            "Pick Demo (or NIM) on first launch",
            "Open Lab 1 Notebook Studio",
            "Play the simple walkthrough",
            "Run the class-imbalance twin after a prediction",
            "Defend in the assessment arena",
        ],
    }


@router.get("/graph")
def graph(db: Session = Depends(get_db)) -> dict:
    nodes = [{"id": c.id, "label": c.name, "tags": c.tags} for c in db.query(Concept).all()]
    edges = [{"source": e.src, "target": e.dst, "rel": e.rel} for e in db.query(ConceptEdge).all()]
    return {"nodes": nodes, "edges": edges}
