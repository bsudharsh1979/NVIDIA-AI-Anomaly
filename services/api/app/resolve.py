"""Resolve notebooks/sources/spans by deterministic sid, file name, or legacy int."""

from __future__ import annotations

from fastapi import HTTPException
from sqlalchemy.orm import Session

from app.db.models import Notebook, SourceArtifact, SourceSpan

STALE_NOTEBOOK = (
    "Unknown notebook. Content ids are sha1(path) and survive restarts; integer ids from an old "
    "container are stale. Open /notebooks or retry with the file name "
    "(for example Lab1-Anomaly Detection in Network Data using GPU-Accelerated XGBoost.ipynb)."
)
STALE_SOURCE = (
    "Unknown source. If you bookmarked an old integer id, that link is stale after a cold start. "
    "Use the file name or a sid from GET /sources."
)
STALE_SPAN = (
    "Unknown span. Span ids are sha1(artifact:locator:kind:seq). Refresh the source page."
)


def resolve_notebook(db: Session, key: str) -> Notebook:
    key = (key or "").strip()
    if not key:
        raise HTTPException(404, STALE_NOTEBOOK)
    row = db.query(Notebook).filter(Notebook.sid == key).one_or_none()
    if row:
        return row
    row = db.query(Notebook).filter(Notebook.file == key).one_or_none()
    if row:
        return row
    # prefix / contains (Lab1, Assessment.ipynb, etc.)
    row = db.query(Notebook).filter(Notebook.file.ilike(f"%{key}%")).order_by(Notebook.order_index).first()
    if row:
        return row
    if key.isdigit():
        row = db.get(Notebook, int(key))
        if row:
            return row
    raise HTTPException(404, STALE_NOTEBOOK)


def resolve_source(db: Session, key: str) -> SourceArtifact:
    key = (key or "").strip()
    if not key:
        raise HTTPException(404, STALE_SOURCE)
    row = db.query(SourceArtifact).filter(SourceArtifact.sid == key).one_or_none()
    if row:
        return row
    row = db.query(SourceArtifact).filter(SourceArtifact.file == key).one_or_none()
    if row:
        return row
    row = db.query(SourceArtifact).filter(SourceArtifact.file.ilike(f"%{key}%")).first()
    if row:
        return row
    if key.isdigit():
        row = db.get(SourceArtifact, int(key))
        if row:
            return row
    raise HTTPException(404, STALE_SOURCE)


def resolve_span(db: Session, key: str) -> SourceSpan:
    key = (key or "").strip()
    if not key:
        raise HTTPException(404, STALE_SPAN)
    row = db.query(SourceSpan).filter(SourceSpan.sid == key).one_or_none()
    if row:
        return row
    if key.isdigit():
        row = db.get(SourceSpan, int(key))
        if row:
            return row
    raise HTTPException(404, STALE_SPAN)
