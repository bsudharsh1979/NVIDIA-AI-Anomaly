"""Hybrid lexical retrieval over source spans. Optional hashed embeddings."""

from __future__ import annotations

import math
import re
from collections import Counter

from sqlalchemy.orm import Session

from app.db.models import SourceSpan

TOKEN = re.compile(r"[a-z0-9_]+")
STOP = {
    "the", "a", "an", "and", "or", "of", "to", "in", "on", "for", "is", "are", "we", "this", "that",
    "with", "as", "by", "be", "it", "from", "at", "our", "you", "your", "will", "can", "if",
}


def tokenize(text: str) -> list[str]:
    return [t for t in TOKEN.findall(text.lower()) if t not in STOP and len(t) > 1]


def hashed_embedding(text: str, dim: int = 64) -> list[float]:
    vec = [0.0] * dim
    for tok in tokenize(text):
        h = hash(tok) % dim
        vec[h] += 1.0
    n = math.sqrt(sum(x * x for x in vec)) or 1.0
    return [x / n for x in vec]


def cosine(a: list[float], b: list[float]) -> float:
    return sum(x * y for x, y in zip(a, b))


def search_spans(db: Session, query: str, k: int = 6, source_type: str | None = None) -> list[dict]:
    q_tokens = tokenize(query)
    q_set = set(q_tokens)
    q_emb = hashed_embedding(query)
    rows = db.query(SourceSpan).all()
    scored = []
    for span in rows:
        if source_type:
            loc = span.locator or {}
            if loc.get("source_type") != source_type and span.cell_type != source_type:
                continue
        text = f"{span.heading}\n{span.text}"
        tokens = tokenize(text)
        if not tokens:
            continue
        tf = Counter(tokens)
        overlap = sum(tf[t] for t in q_set)
        lexical = overlap / (1 + math.log(1 + len(tokens)))
        if q_set and q_set <= set(tokens):
            lexical += 2.0
        heading_tokens = set(tokenize(span.heading or ""))
        lexical += 1.5 * len(q_set & heading_tokens)
        emb = span.embedding or hashed_embedding(text[:4000])
        sem = cosine(q_emb, emb)
        score = 0.65 * lexical + 0.35 * sem * 5
        if score <= 0:
            continue
        scored.append((score, span))
    scored.sort(key=lambda x: x[0], reverse=True)
    out = []
    for score, span in scored[:k]:
        out.append(
            {
                "id": span.id,
                "score": round(float(score), 4),
                "heading": span.heading,
                "snippet": (span.text or "")[:500],
                "locator": span.locator,
                "evidence_type": span.evidence_type,
            }
        )
    return out
