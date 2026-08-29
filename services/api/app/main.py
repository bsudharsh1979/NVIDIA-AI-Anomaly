from __future__ import annotations

import json
import sys
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any

from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI, File, HTTPException, UploadFile, WebSocket
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "services" / "twin-engine"))
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from twin_engine import PRESETS, SUGGESTIONS, TWIN_META, TwinControls, run_twin  # noqa: E402
from twin_engine.state import EvidenceType  # noqa: E402

from app.academy_routes import router as academy_router  # noqa: E402
from app.config import settings  # noqa: E402
from app.content.knowledge import CONCEPTS, LESSONS, all_concepts  # noqa: E402
from app.content.walkthrough import build_walkthrough  # noqa: E402
from app.resolve import resolve_notebook, resolve_source  # noqa: E402
from app.db.models import (  # noqa: E402
    Bookmark,
    Concept,
    ConceptEdge,
    Experiment,
    LearnerPrediction,
    LessonProgress,
    MasteryState,
    Misconception,
    Note,
    Notebook,
    NotebookCell,
    ProviderTrace,
    Question,
    QuestionAttempt,
    ResumeState,
    ReviewItem,
    SourceArtifact,
    SourceSpan,
    TutorMessage,
    TutorSession,
    TwinRun,
    User,
)
from app.db.session import get_db, init_db  # noqa: E402
from app.experiments.importing import confounders, explain_experiment, parse_import  # noqa: E402
from app.ingest.pipeline import ingest_all  # noqa: E402
from app.learning.mastery import apply_evidence, get_mastery, heatmap, utcnow  # noqa: E402
from app.providers.llm import provider_from_id  # noqa: E402
from app.providers.research import PerplexityResearchProvider  # noqa: E402
from app.providers.voice import voice_from_id  # noqa: E402
from app.retrieval.search import hashed_embedding, search_spans  # noqa: E402
from app.tutor.engine import answer as tutor_answer  # noqa: E402
from app.tutor.engine import teachback_score  # noqa: E402
from app.db.session import SessionLocal  # noqa: E402


def _boot() -> None:
    if settings.database_url.startswith("sqlite"):
        db_path = settings.database_url.split("sqlite:///")[-1]
        Path(db_path).parent.mkdir(parents=True, exist_ok=True)
    init_db()
    db = SessionLocal()
    try:
        ingest_all(db)
        pending = db.query(SourceSpan).filter(SourceSpan.embedding.is_(None)).limit(5000).all()
        for span in pending:
            span.embedding = hashed_embedding((span.heading or "") + " " + (span.text or "")[:2000])
        db.commit()
    finally:
        db.close()


@asynccontextmanager
async def lifespan(app: FastAPI):
    _boot()
    yield


app = FastAPI(title="Anomaly Twin Academy API", version="1.1.0", lifespan=lifespan)
CORS_ORIGIN_REGEX = r"https://.*\.modal\.run|http://localhost:\d+|http://127\.0\.0\.1:\d+"
app.add_middleware(
    CORSMiddleware,
    allow_origins=[o.strip() for o in settings.cors_origins.split(",") if o.strip()],
    allow_origin_regex=CORS_ORIGIN_REGEX,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
app.include_router(academy_router, prefix="/api")

images = settings.course_materials_dir / "images"
if images.exists():
    app.mount("/course-assets", StaticFiles(directory=str(images)), name="course-assets")


def current_user(db: Session = Depends(get_db)) -> User:
    u = db.query(User).filter_by(handle="learner").one_or_none()
    if not u:
        u = User(handle="learner", display_name="Learner")
        db.add(u)
        db.commit()
        db.refresh(u)
    return u


@app.get("/health")
def health() -> dict:
    return {"ok": True, "product": "Anomaly Twin Academy"}


class ProviderConfig(BaseModel):
    tutor_provider: str = "demo"
    voice_provider: str = "none"
    research_mode: bool = False
    explanation_depth: str = "engineer"


@app.get("/api/v1/providers/status")
def provider_status(user: User = Depends(current_user)) -> dict:
    tutors = [provider_from_id(p).health() for p in ("demo", "openai", "nvidia_nim")]
    voices = [voice_from_id(p).health() for p in ("none", "elevenlabs", "sarvam", "openai_realtime")]
    research = PerplexityResearchProvider().health()
    ov = {"id": "omniverse", "status": "offline", "detail": "No Kit app in this repo; bridge optional"}
    return {
        "selected": {
            "tutor_provider": user.tutor_provider,
            "voice_provider": user.voice_provider,
            "research_mode": user.research_mode,
            "explanation_depth": user.explanation_depth,
        },
        "tutors": tutors,
        "voices": voices,
        "research": research,
        "omniverse": ov,
        "ask": "Which API do you want for tutoring? Demo (offline), OpenAI, or NVIDIA NIM.",
    }


@app.post("/api/v1/providers/configure")
def configure_providers(body: ProviderConfig, db: Session = Depends(get_db), user: User = Depends(current_user)) -> dict:
    if body.tutor_provider not in ("demo", "openai", "nvidia_nim"):
        raise HTTPException(400, "tutor_provider must be demo | openai | nvidia_nim")
    p = provider_from_id(body.tutor_provider)
    h = p.health()
    if body.tutor_provider != "demo" and h.get("status") not in ("connected", "configured"):
        # Do not silent-switch; keep requested but report
        user.tutor_provider = body.tutor_provider
        db.commit()
        return {"ok": False, "warning": f"{body.tutor_provider} is {h.get('status')}: {h.get('detail')}", "health": h, "selected": body.tutor_provider}
    user.tutor_provider = body.tutor_provider
    user.voice_provider = body.voice_provider
    user.research_mode = body.research_mode
    user.explanation_depth = body.explanation_depth
    db.commit()
    return {"ok": True, "health": h, "selected": body.model_dump()}


@app.get("/api/v1/home")
def home(db: Session = Depends(get_db), user: User = Depends(current_user)) -> dict:
    hm = heatmap(db, user.id)
    by_id = {h["concept_id"]: h for h in hm}
    weak = sorted(hm, key=lambda x: x["score"])[:5]
    strong = sorted(hm, key=lambda x: -x["score"])[:5]
    due = (
        db.query(ReviewItem)
        .filter(ReviewItem.user_id == user.id, ReviewItem.due <= utcnow())
        .count()
    )
    mis = db.query(MasteryState).filter(MasteryState.user_id == user.id).all()
    mc = sum(len(m.misconception_tags or []) for m in mis)
    resume = db.query(ResumeState).filter_by(user_id=user.id).one_or_none()
    overall = sum(h["score"] for h in hm) / max(1, len(hm))
    plan = _thirty_min_plan(weak)
    return {
        "overall_mastery": round(overall, 3),
        "heatmap": hm,
        "weakest": weak,
        "strongest": strong,
        "reviews_due": due,
        "misconception_count": mc,
        "assessment_readiness": round(min(1.0, (by_id.get("assessment-gates") or {}).get("score", 0) * 0.5 + overall * 0.5), 3),
        "resume": {"summary": resume.summary, "route": resume.route} if resume else None,
        "today_plan": plan,
        "questions": {
            "know": "See heatmap and overall mastery.",
            "forgetting": f"{due} reviews due.",
            "next": plan[0]["title"] if plan else "Take the diagnostic.",
            "blocker": (weak[0]["concept_id"] if weak else "none"),
            "notebook": "Lab1" if not weak else "Lab2" if any("auto" in w["concept_id"] for w in weak) else "Lab1",
            "twin": (next((c["twin_id"] for c in CONCEPTS if weak and c["id"] == weak[0]["concept_id"]), "class-imbalance")),
        },
    }


def _thirty_min_plan(weak: list[dict]) -> list[dict]:
    if not weak:
        return [
            {"minutes": 8, "title": "Diagnostic", "href": "/practice?mode=diagnostic"},
            {"minutes": 10, "title": "Imbalance twin", "href": "/twins/class-imbalance"},
            {"minutes": 12, "title": "Lab 1 notebook flow", "href": "/notebooks"},
        ]
    cid = weak[0]["concept_id"]
    c = next((x for x in CONCEPTS if x["id"] == cid), CONCEPTS[0])
    return [
        {"minutes": 8, "title": f"Review {c['name']}", "href": f"/concepts/{c['id']}"},
        {"minutes": 12, "title": f"Twin: {c['twin_id']}", "href": f"/twins/{c['twin_id']}"},
        {"minutes": 10, "title": "Spaced review cards", "href": "/review"},
    ]


@app.get("/api/v1/concepts")
def list_concepts(db: Session = Depends(get_db)) -> list[dict]:
    return [
        {"id": c.id, "name": c.name, "summary": c.summary, "tags": c.tags, "twin_id": c.twin_id, "sources": c.sources}
        for c in db.query(Concept).all()
    ]


@app.get("/api/v1/concepts/{cid}")
def get_concept(cid: str, db: Session = Depends(get_db), user: User = Depends(current_user)) -> dict:
    c = db.get(Concept, cid)
    if not c:
        raise HTTPException(404)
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
            if cid in x.pair.replace(" vs ", " ").split() or cid in x.id or cid in (x.remediation or "")
        ][:8],
        "mastery": {"score": ms.score, "confidence": ms.confidence, "attempts": ms.attempts},
    }


@app.get("/api/v1/graph")
def graph(db: Session = Depends(get_db)) -> dict:
    nodes = [{"id": c.id, "label": c.name, "tags": c.tags} for c in db.query(Concept).all()]
    edges = [{"source": e.src, "target": e.dst, "rel": e.rel} for e in db.query(ConceptEdge).all()]
    return {"nodes": nodes, "edges": edges}


@app.get("/api/v1/lessons")
def lessons() -> list[dict]:
    return LESSONS


@app.get("/api/v1/lessons/{lid}")
def lesson(lid: str, db: Session = Depends(get_db), user: User = Depends(current_user)) -> dict:
    item = next((l for l in LESSONS if l["id"] == lid or l["slug"] == lid), None)
    if not item:
        raise HTTPException(404)
    prog = db.query(LessonProgress).filter_by(user_id=user.id, lesson_id=item["id"]).one_or_none()
    return {**item, "progress": prog.data if prog else {"step": "explain"}}


class LessonStep(BaseModel):
    step: str
    data: dict[str, Any] = Field(default_factory=dict)


@app.post("/api/v1/lessons/{lid}/progress")
def lesson_progress(lid: str, body: LessonStep, db: Session = Depends(get_db), user: User = Depends(current_user)) -> dict:
    item = next((l for l in LESSONS if l["id"] == lid or l["slug"] == lid), None)
    if not item:
        raise HTTPException(404)
    row = db.query(LessonProgress).filter_by(user_id=user.id, lesson_id=item["id"]).one_or_none()
    if not row:
        row = LessonProgress(user_id=user.id, lesson_id=item["id"], step=body.step, data=body.data)
        db.add(row)
    else:
        row.step = body.step
        row.data = {**(row.data or {}), **body.data, "step": body.step}
    if body.step == "predict":
        db.add(
            LearnerPrediction(
                user_id=user.id,
                twin_id=item.get("twin_id") or "",
                prompt=item.get("predict_prompt") or "",
                predicted=body.data.get("predicted"),
            )
        )
        for cid in item.get("concept_ids") or []:
            apply_evidence(db, user.id, cid, "predict", True)
    db.commit()
    return {"ok": True, "step": row.step}


@app.get("/api/v1/notebooks")
def notebooks(db: Session = Depends(get_db)) -> list[dict]:
    rows = db.query(Notebook).order_by(Notebook.order_index).all()
    return [{"id": n.sid, "file": n.file, "title": n.title, "order": n.order_index, "overview": n.overview, "cells": len(n.cells)} for n in rows]


@app.get("/api/v1/notebooks/{nid}/walkthrough")
def notebook_walkthrough_v1(nid: str, depth: str = "simple", db: Session = Depends(get_db)) -> dict:
    n = resolve_notebook(db, nid)
    n_cells = db.query(NotebookCell).filter_by(notebook_id=n.id).count()
    payload = build_walkthrough(n.file, n_cells, depth)
    payload["id"] = n.sid
    return payload


@app.get("/api/v1/notebooks/{nid}")
def notebook(nid: str, db: Session = Depends(get_db), user: User = Depends(current_user)) -> dict:
    n = resolve_notebook(db, nid)
    cells = (
        db.query(NotebookCell).filter_by(notebook_id=n.id).order_by(NotebookCell.cell_index).all()
    )
    apply_evidence(db, user.id, "kdd99" if n.order_index == 1 else "autoencoder" if n.order_index == 2 else "gan" if n.order_index == 3 else "nsl-kdd", "viewed", True)
    db.commit()
    return {
        "id": n.sid,
        "file": n.file,
        "title": n.title,
        "overview": n.overview,
        "cells": [
            {
                "index": c.cell_index,
                "type": c.cell_type,
                "source": c.source,
                "outputs": c.outputs,
                "execution_count": c.execution_count,
                "pedagogy": c.pedagogy,
                "locator": {"source_type": "notebook", "file": n.file, "cell_index": c.cell_index},
                "output_evidence": "EXPECTED_RESULT" if c.outputs else None,
                "never_execute": True,
            }
            for c in cells
        ],
    }


@app.get("/api/v1/sources")
def sources(db: Session = Depends(get_db)) -> list[dict]:
    arts = db.query(SourceArtifact).all()
    return [{"id": a.sid, "type": a.source_type, "file": a.file, "title": a.title} for a in arts]


@app.get("/api/v1/sources/{sid}")
def source_detail(sid: str, db: Session = Depends(get_db)) -> dict:
    a = resolve_source(db, sid)
    spans = db.query(SourceSpan).filter_by(artifact_id=a.id).all()
    return {
        "id": a.sid,
        "type": a.source_type,
        "file": a.file,
        "title": a.title,
        "spans": [
            {"id": s.sid, "locator": s.locator, "heading": s.heading, "text": s.text, "evidence_type": s.evidence_type, "cell_type": s.cell_type}
            for s in spans
        ],
    }


class SearchBody(BaseModel):
    q: str
    k: int = 8
    source_type: str | None = None


@app.post("/api/v1/search")
def search(body: SearchBody, db: Session = Depends(get_db)) -> dict:
    return {"hits": search_spans(db, body.q, k=body.k, source_type=body.source_type)}


class ChatBody(BaseModel):
    message: str
    session_id: int | None = None
    depth: str | None = None


@app.post("/api/v1/tutor/chat")
def chat(body: ChatBody, db: Session = Depends(get_db), user: User = Depends(current_user)) -> dict:
    sess = db.get(TutorSession, body.session_id) if body.session_id else None
    if not sess:
        sess = TutorSession(user_id=user.id, mode="research" if user.research_mode else "course", provider=user.tutor_provider)
        db.add(sess)
        db.flush()
    history = [{"role": m.role, "content": m.content} for m in sess.messages]
    depth = body.depth or user.explanation_depth
    result = tutor_answer(db, user, body.message, sess.mode, depth, user.tutor_provider, history)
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
            provider=tel.get("provider") or user.tutor_provider,
            model=tel.get("model") or "",
            feature="tutor",
            input_tokens=int(tel.get("input_tokens") or 0),
            output_tokens=int(tel.get("output_tokens") or 0),
            latency_ms=float(tel.get("latency_ms") or 0),
            ttft_ms=tel.get("ttft_ms"),
            tpot_ms=tel.get("tpot_ms"),
        )
    )
    apply_evidence(db, user.id, "anomaly", "explain", True)
    _set_resume(db, user, f"Last tutor turn: {body.message[:120]}", "/tutor")
    db.commit()
    return {"session_id": sess.id, **result}


class TeachBody(BaseModel):
    concept_id: str
    transcript: str


@app.post("/api/v1/tutor/teachback")
def teachback(body: TeachBody, db: Session = Depends(get_db), user: User = Depends(current_user)) -> dict:
    scored = teachback_score(body.transcript, body.concept_id)
    apply_evidence(db, user.id, body.concept_id, "teachback", scored["score"] >= 0.45, extra={"score": scored["score"]})
    ms = get_mastery(db, user.id, body.concept_id)
    ms.teachback = scored["score"]
    db.commit()
    return scored


@app.get("/api/v1/twins")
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


@app.post("/api/v1/twins/{tid}/run")
def twin_run(tid: str, body: TwinBody, db: Session = Depends(get_db), user: User = Depends(current_user)) -> dict:
    if tid not in PRESETS:
        raise HTTPException(404)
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


@app.websocket("/api/v1/twins/stream")
async def twin_stream(ws: WebSocket) -> None:
    await ws.accept()
    await ws.send_json({"hello": "omniverse-bridge", "evidence_type": "SIMULATED_RESULT"})
    try:
        while True:
            data = await ws.receive_json()
            tid = data.get("scenario") or "class-imbalance"
            params = data.get("params") or PRESETS.get(tid, {})
            if tid not in PRESETS:
                await ws.send_json({"error": "unknown scenario"})
                continue
            state = run_twin(TwinControls(scenario=tid, params=params))  # type: ignore[arg-type]
            await ws.send_json(json.loads(state.model_dump_json()))
    except Exception:
        try:
            await ws.close()
        except Exception:
            pass


@app.get("/api/v1/practice/next")
def practice_next(kind: str | None = None, db: Session = Depends(get_db), user: User = Depends(current_user)) -> dict:
    q = db.query(Question)
    if kind:
        q = q.filter(Question.kind == kind)
    # prefer weak concepts
    weak = [h["concept_id"] for h in sorted(heatmap(db, user.id), key=lambda x: x["score"])[:8]]
    row = None
    if weak:
        row = q.filter(Question.concept_id.in_(weak)).order_by(Question.id).first()
    if not row:
        row = q.order_by(Question.id).first()
    if not row:
        raise HTTPException(404)
    return _q_public(row)


@app.get("/api/v1/practice/diagnostic")
def diagnostic_set(db: Session = Depends(get_db)) -> dict:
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
        "gan-loop",
        "nsl-kdd",
        "assessment-gates",
        "one-hot",
        "minmax",
    ]
    items = []
    for cid in wanted:
        row = db.query(Question).filter(Question.concept_id == cid, Question.kind == "recall").first()
        if row:
            items.append(_q_public(row))
    return {"questions": items, "title": "Adaptive diagnostic — fundamentals through assessment"}


class AttemptBody(BaseModel):
    question_id: str
    response: Any
    latency_ms: int = 0
    hint_used: bool = False


@app.post("/api/v1/practice/attempt")
def attempt(body: AttemptBody, db: Session = Depends(get_db), user: User = Depends(current_user)) -> dict:
    q = db.get(Question, body.question_id)
    if not q:
        raise HTTPException(404)
    correct = _grade(q, body.response)
    db.add(QuestionAttempt(user_id=user.id, question_id=q.id, response=body.response, correct=correct, latency_ms=body.latency_ms))
    kind = "recall" if q.bloom <= 2 else "apply" if q.bloom >= 5 else "diagnose"
    apply_evidence(db, user.id, q.concept_id, kind, correct, extra={"question": q.id})
    ms = get_mastery(db, user.id, q.concept_id)
    if body.hint_used:
        ms.hints += 1
    why = None
    if not correct:
        why = {
            "your_answer": body.response,
            "what_this_suggests": (q.why_wrong or {}).get(str(body.response), "A nearby misconception."),
            "missing_distinction": next((m.distinction for m in db.query(Misconception).all() if q.concept_id in m.pair or q.concept_id in m.id), q.explanation),
            "source": q.source,
            "simple_correction": q.explanation,
            "try_again": True,
        }
        tags = list(ms.misconception_tags or [])
        tags.append(q.concept_id)
        ms.misconception_tags = tags[-12:]
        db.add(ReviewItem(user_id=user.id, question_id=q.id, concept_id=q.concept_id, due=utcnow() + timedelta(hours=4), reason="incorrect"))
    db.commit()
    return {"correct": correct, "explanation": q.explanation if correct or body.hint_used else None, "why_wrong": why, "source": q.source, "mastery": ms.score}


def _grade(q: Question, response: Any) -> bool:
    ans = q.answer
    if isinstance(ans, int) and isinstance(response, str) and response.isdigit():
        response = int(response)
    if isinstance(ans, list):
        return sorted(ans) == sorted(response if isinstance(response, list) else [response])
    return response == ans


def _q_public(q: Question) -> dict:
    return {
        "id": q.id,
        "kind": q.kind,
        "bloom": q.bloom,
        "concept_id": q.concept_id,
        "stem": q.stem,
        "options": q.options,
        "source": q.source,
        "level": ["recall", "explain", "predict", "diagnose", "optimize", "design", "defend"][min(6, max(0, q.bloom - 1))],
    }


@app.get("/api/v1/review/due")
def review_due(db: Session = Depends(get_db), user: User = Depends(current_user)) -> dict:
    rows = db.query(ReviewItem).filter(ReviewItem.user_id == user.id, ReviewItem.due <= utcnow()).limit(40).all()
    cards = []
    for r in rows:
        q = db.get(Question, r.question_id) if r.question_id else None
        if q:
            cards.append(_q_public(q))
        else:
            c = db.get(Concept, r.concept_id)
            if c:
                cards.append({"id": f"concept-{c.id}", "kind": "recall", "stem": f"Explain: {c.name}", "concept_id": c.id, "options": [], "source": (c.sources or [None])[0]})
    return {"due": cards, "count": len(cards)}


@app.post("/api/v1/experiments/import")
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


@app.get("/api/v1/experiments")
def list_experiments(db: Session = Depends(get_db), user: User = Depends(current_user)) -> list[dict]:
    rows = db.query(Experiment).filter_by(user_id=user.id).order_by(Experiment.id.desc()).all()
    return [
        {"id": e.id, "name": e.name, "kind": e.kind, "metrics": e.metrics, "evidence_type": e.evidence_type, "created_at": e.created_at.isoformat()}
        for e in rows
    ]


class CompareBody(BaseModel):
    a: int
    b: int


@app.post("/api/v1/experiments/compare")
def compare_exp(body: CompareBody, db: Session = Depends(get_db), user: User = Depends(current_user)) -> dict:
    a = db.get(Experiment, body.a)
    b = db.get(Experiment, body.b)
    if not a or not b:
        raise HTTPException(404)
    warns = confounders({"metadata": a.metadata_, "metrics": a.metrics}, {"metadata": b.metadata_, "metrics": b.metrics})
    keys = set(a.metrics) | set(b.metrics)
    delta = {k: (a.metrics.get(k), b.metrics.get(k)) for k in keys}
    return {
        "a": {"id": a.id, "metrics": a.metrics, "evidence_type": a.evidence_type},
        "b": {"id": b.id, "metrics": b.metrics, "evidence_type": b.evidence_type},
        "confounders": warns,
        "delta": delta,
        "normalized": _normalize(a.metrics, b.metrics),
    }


def _normalize(a: dict, b: dict) -> dict:
    out = {}
    for k in ("throughput", "requests_per_sec", "tokens_per_sec"):
        if k in a and k in b:
            out[k] = {"a": a[k], "b": b[k]}
    return out


class NoteBody(BaseModel):
    target: dict[str, Any]
    body: str


@app.get("/api/v1/notes")
def notes(db: Session = Depends(get_db), user: User = Depends(current_user)) -> list[dict]:
    return [{"id": n.id, "target": n.target, "body": n.body} for n in db.query(Note).filter_by(user_id=user.id).all()]


@app.post("/api/v1/notes")
def add_note(body: NoteBody, db: Session = Depends(get_db), user: User = Depends(current_user)) -> dict:
    n = Note(user_id=user.id, target=body.target, body=body.body)
    db.add(n)
    db.commit()
    return {"id": n.id}


class BookmarkBody(BaseModel):
    target: dict[str, Any]
    label: str = ""


@app.get("/api/v1/bookmarks")
def bookmarks(db: Session = Depends(get_db), user: User = Depends(current_user)) -> list[dict]:
    return [{"id": b.id, "target": b.target, "label": b.label} for b in db.query(Bookmark).filter_by(user_id=user.id).all()]


@app.post("/api/v1/bookmarks")
def add_bookmark(body: BookmarkBody, db: Session = Depends(get_db), user: User = Depends(current_user)) -> dict:
    b = Bookmark(user_id=user.id, target=body.target, label=body.label)
    db.add(b)
    db.commit()
    return {"id": b.id}


@app.get("/api/v1/integrity")
def integrity(db: Session = Depends(get_db)) -> dict:
    qs = db.query(Question).all()
    sourced = sum(1 for q in qs if q.source)
    concepts = db.query(Concept).count()
    spans = db.query(SourceSpan).count()
    return {
        "questions_total": len(qs),
        "questions_with_source": sourced,
        "unsupported_questions": len(qs) - sourced,
        "concepts": concepts,
        "spans": spans,
        "conflicting": 0,
        "awaiting_validation": sum(1 for q in qs if not q.validated),
    }


@app.get("/api/v1/cost")
def cost(db: Session = Depends(get_db)) -> dict:
    rows = db.query(ProviderTrace).all()
    return {
        "calls": len(rows),
        "input_tokens": sum(r.input_tokens for r in rows),
        "output_tokens": sum(r.output_tokens for r in rows),
        "by_provider": _group(rows),
    }


def _group(rows: list[ProviderTrace]) -> dict:
    out: dict[str, dict] = {}
    for r in rows:
        d = out.setdefault(r.provider, {"calls": 0, "input_tokens": 0, "output_tokens": 0})
        d["calls"] += 1
        d["input_tokens"] += r.input_tokens
        d["output_tokens"] += r.output_tokens
    return out


@app.get("/api/v1/misconceptions")
def misconceptions(db: Session = Depends(get_db)) -> list[dict]:
    return [
        {"id": m.id, "pair": m.pair, "belief": m.belief, "distinction": m.distinction, "remediation": m.remediation, "sources": m.sources}
        for m in db.query(Misconception).all()
    ]


class AssessmentSubmit(BaseModel):
    architecture: str
    defense: str
    twin_metrics: dict[str, Any] = Field(default_factory=dict)


@app.post("/api/v1/assessment/submit")
def assessment_submit(body: AssessmentSubmit, db: Session = Depends(get_db), user: User = Depends(current_user)) -> dict:
    allowed = {"xgboost", "autoencoder", "gan", "xgboost+autoencoder", "1P:1D-not-applicable"}
    notes = []
    if body.architecture not in allowed and "xgboost" not in body.architecture.lower():
        notes.append("Architecture label is free-form; grade on defense quality.")
    defense_score = min(1.0, len(body.defense.split()) / 80)
    required = ["nsl-kdd", "accuracy", "threshold", "imbalance"]
    hits = sum(1 for r in required if r.replace("-", " ") in body.defense.lower() or r in body.defense.lower())
    apply_evidence(db, user.id, "assessment-gates", "design", defense_score > 0.3 and hits >= 1)
    db.commit()
    return {
        "architecture": body.architecture,
        "reasoning_score": round(0.5 * defense_score + 0.5 * hits / len(required), 3),
        "covered": hits,
        "required_concepts": required,
        "evidence_type": "TUTOR_INTERPRETATION",
        "note": "Graded on defense, not on a single 'winning' detector. GPU constraints in source: assessment wants GPU XGB + AE accuracy gates.",
    }


@app.get("/api/v1/progress")
def progress(db: Session = Depends(get_db), user: User = Depends(current_user)) -> dict:
    return {"heatmap": heatmap(db, user.id), "attempts": db.query(QuestionAttempt).filter_by(user_id=user.id).count()}


def _set_resume(db: Session, user: User, summary: str, route: str) -> None:
    row = db.query(ResumeState).filter_by(user_id=user.id).one_or_none()
    if not row:
        db.add(ResumeState(user_id=user.id, summary=summary, route=route, payload={}))
    else:
        row.summary = summary
        row.route = route


class VoiceTTS(BaseModel):
    text: str
    provider: str | None = None
    language: str | None = "en"
    clip: bool = False


@app.post("/api/v1/voice/tts")
def tts(body: VoiceTTS, user: User = Depends(current_user)) -> dict:
    v = voice_from_id(body.provider or user.voice_provider or "auto")
    try:
        return v.tts(body.text, clip=body.clip, language=body.language or "en")
    except Exception as e:
        return {"audio_b64": None, "detail": str(e)[:200], "status": "offline", "clip": body.clip}


class InterruptBody(BaseModel):
    session_id: int | None = None


@app.post("/api/v1/voice/interrupt")
def interrupt(body: InterruptBody) -> dict:
    return {"ok": True, "detail": "Client should abort audio playback / WebRTC; server turn cancelled."}
