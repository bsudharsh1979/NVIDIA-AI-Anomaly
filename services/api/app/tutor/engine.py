from __future__ import annotations

from app.content.knowledge import CONCEPTS, all_concepts
from app.providers.llm import TutorModelProvider, provider_from_id
from app.providers.research import PerplexityResearchProvider
from app.retrieval.search import search_spans

SYSTEM_COURSE = """You are the Anomaly Twin Academy tutor for NVIDIA DLI 'Applications of AI for Anomaly Detection'.
Course Mode rules:
- Use ONLY supplied notebooks/slides, learner notes, and imported ACTUAL_RUN evidence provided in context.
- If not in that context, say: This is not established by the supplied course material.
- Never execute code, shell, kubectl, docker, or pickle payloads.
- Distinguish COURSE_SOURCE, EXPECTED_RESULT, SIMULATED_RESULT, ACTUAL_RUN, TUTOR_INTERPRETATION.
- Do not teach NIM/Dynamo/KEDA unless the learner left the course; those are not this repo's labs.
- Be concise; expand if asked simpler/deeper/analogy/quiz/hint.
- Socratic when the learner is wrong: identify misconception, one hint, retry.
"""

SYSTEM_RESEARCH = SYSTEM_COURSE + """
Research Mode is ON. You MAY use EXTERNAL_RESEARCH snippets. Label them. Never silently overwrite the DLI explanation.
"""


def build_system(mode: str, depth: str, hits: list[dict], notes: str = "") -> str:
    sys = SYSTEM_COURSE if mode != "research" else SYSTEM_RESEARCH
    sys += f"\nExplanation depth: {depth} (school | engineer | research)."
    if hits:
        sys += "\n\nRetrieved COURSE_SOURCE:\n"
        for h in hits:
            sys += f"\n[{h.get('evidence_type')}] {h.get('locator')}: {h.get('snippet')[:400]}\n"
    if notes:
        sys += f"\n\nLearner notes:\n{notes[:1500]}"
    return sys


def detect_intent(text: str) -> str:
    t = text.lower()
    mapping = [
        ("quiz me", "quiz"),
        ("test me", "quiz"),
        ("challenge", "quiz"),
        ("hint", "hint"),
        ("don't reveal", "hint"),
        ("show source", "source"),
        ("show notebook", "notebook"),
        ("line-by-line", "notebook"),
        ("digital twin", "twin"),
        ("run scenario", "twin"),
        ("what happens if", "twin"),
        ("teach me this in 10", "sprint"),
        ("let me teach", "teachback"),
        ("interview", "interview"),
        ("assessment", "assessment"),
        ("simpler", "simpler"),
        ("deeper", "deeper"),
        ("analogy", "analogy"),
        ("telemetry", "telemetry"),
        ("compare", "compare"),
        ("debug", "debug"),
        ("what should i learn next", "next"),
    ]
    for k, v in mapping:
        if k in t:
            return v
    return "explain"


def teachback_score(transcript: str, concept_id: str) -> dict:
    concept = next((c for c in all_concepts() if c["id"] == concept_id), None)
    if not concept:
        return {"correct": [], "partial": [], "missing": ["unknown concept"], "confused": [], "score": 0}
    needles = {
        concept["id"]: concept["summary"],
        "must": concept["engineer"][:400],
    }
    extra_keys = [w for w in concept["engineer"].replace(",", " ").split() if len(w) > 6][:12]
    text = transcript.lower()
    correct, missing = [], []
    for w in extra_keys:
        if w.lower().strip(".").lower() in text:
            correct.append(w)
        else:
            missing.append(w)
    score = len(correct) / max(1, len(correct) + len(missing) * 0.5)
    return {
        "correct": correct[:8],
        "partial": [],
        "missing": missing[:8],
        "confused": [],
        "suggested": concept["engineer"][:500],
        "score": round(min(1.0, score), 3),
        "summary": concept["summary"],
    }


def answer(db, user, message: str, mode: str, depth: str, provider_id: str, history: list[dict]) -> dict:
    intent = detect_intent(message)
    hits = search_spans(db, message, k=6)
    notes = ""
    system = build_system(mode, depth, hits, notes)
    provider: TutorModelProvider = provider_from_id(provider_id)
    health = provider.health()
    used = provider_id
    if health.get("status") not in ("connected", "configured") and provider_id != "demo":
        provider = provider_from_id("demo")
        used = "demo"
        fallback = True
    else:
        fallback = False
    extra = {"db": db, "mode": mode, "citations": hits}
    try:
        result = provider.complete(history + [{"role": "user", "content": message}], system=system, extra=extra)
    except Exception as e:
        provider = provider_from_id("demo")
        used = "demo"
        fallback = True
        result = provider.complete(history + [{"role": "user", "content": message}], system=system, extra=extra)
        result["text"] = f"Provider error ({e.__class__.__name__}). Showing demo retrieval instead.\n\n" + result["text"]

    if mode == "research" and "current" in message.lower():
        research = PerplexityResearchProvider().search(message)
        if research.get("text") and "not configured" not in research["text"].lower():
            result["text"] += "\n\n---\nEXTERNAL_RESEARCH\n" + research["text"][:2500]
            result["research"] = research

    result["intent"] = intent
    result["provider_used"] = used
    result["provider_fallback"] = fallback
    result["citations"] = hits
    return result
