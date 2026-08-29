"""Explainable mastery + compact FSRS-4.5-inspired scheduler."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone

from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.db.models import MasteryState, ReviewItem

WEIGHTS = {
    "viewed": 0.05,
    "recognition": 0.1,
    "recall": 0.25,
    "explain": 0.4,
    "predict": 0.55,
    "diagnose": 0.6,
    "apply": 0.75,
    "design": 0.85,
    "teachback": 0.8,
}

# FSRS-ish weights (simplified)
W = [0.4, 0.6, 2.4, 5.8, 4.93, 0.94, 0.86, 0.01, 1.49, 0.14, 0.94, 2.18, 0.05, 0.34, 1.26, 0.29, 2.61]


def utcnow() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


def get_mastery(db: Session, user_id: int, concept_id: str) -> MasteryState:
    row = db.query(MasteryState).filter_by(user_id=user_id, concept_id=concept_id).one_or_none()
    if row:
        return row
    try:
        with db.begin_nested():
            row = MasteryState(user_id=user_id, concept_id=concept_id)
            db.add(row)
            db.flush()
    except IntegrityError:
        row = db.query(MasteryState).filter_by(user_id=user_id, concept_id=concept_id).one()
    return row


def apply_evidence(db: Session, user_id: int, concept_id: str, kind: str, success: bool, extra: dict | None = None) -> MasteryState:
    row = get_mastery(db, user_id, concept_id)
    w = WEIGHTS.get(kind, 0.2)
    delta = w if success else -0.5 * w
    row.score = max(0.0, min(1.0, row.score + delta * (1.1 - row.score if success else 1)))
    row.attempts += 1
    if success:
        row.correct += 1
    row.confidence = max(0.05, min(0.95, row.correct / max(1, row.attempts)))
    ev = list(row.evidence or [])
    ev.append({"kind": kind, "success": success, "at": utcnow().isoformat(), **(extra or {})})
    row.evidence = ev[-40:]
    rating = 3 if success else 1
    if kind in ("teachback", "design") and success:
        rating = 4
    _fsrs(row, rating)
    row.last_reviewed = utcnow()
    due = row.next_review or utcnow()
    db.add(ReviewItem(user_id=user_id, question_id="", concept_id=concept_id, due=due, reason=kind))
    return row


def _fsrs(row: MasteryState, rating: int) -> None:
    """rating 1 again … 4 easy."""
    d = row.difficulty
    s = max(0.1, row.stability)
    if row.attempts <= 1:
        s = max(0.3, W[rating - 1])
        d = min(10.0, max(1.0, W[4] - (rating - 3) * W[5]))
    else:
        d = min(10.0, max(1.0, d - W[6] * (rating - 3)))
        s = s * (1 + math_exp(d, rating))
    row.difficulty = d
    row.stability = min(s, 3650.0)
    interval = max(0.2, min(row.stability, 3650.0))
    row.next_review = utcnow() + timedelta(days=interval)


def math_exp(difficulty: float, rating: int) -> float:
    return math_clamp(W[8] * (11 - difficulty) * (0.1 + rating / 4), 0.05, 8.0)


def math_clamp(x: float, lo: float, hi: float) -> float:
    return max(lo, min(hi, x))


def heatmap(db: Session, user_id: int) -> list[dict]:
    rows = db.query(MasteryState).filter_by(user_id=user_id).all()
    return [
        {
            "concept_id": r.concept_id,
            "score": round(r.score, 3),
            "confidence": round(r.confidence, 3),
            "attempts": r.attempts,
            "next_review": r.next_review.isoformat() if r.next_review else None,
            "misconceptions": r.misconception_tags or [],
        }
        for r in rows
    ]
