"""Parse course-materials without executing notebook code or shell."""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

from pptx import Presentation
from pptx.enum.shapes import MSO_SHAPE_TYPE
from sqlalchemy.orm import Session

from app.config import settings
from app.content.knowledge import EDGES, LESSONS, MISCONCEPTIONS, all_concepts
from app.content.notebook_pedagogy import pedagogy_for_cell
from app.content.questions import generate_questions
from app.ids import artifact_sid, content_sha256, span_sid
from app.db.models import (
    Concept,
    ConceptEdge,
    Course,
    Misconception,
    Notebook,
    NotebookCell,
    Question,
    SourceArtifact,
    SourceSpan,
    User,
)

DANGEROUS = re.compile(
    r"(kubectl|helm|docker|rm\s+-|os\.system|subprocess|requests\.(get|post)|socket\.|paramiko)",
    re.I,
)


def _src_join(source: Any) -> str:
    if isinstance(source, list):
        return "".join(source)
    return str(source or "")


def ingest_all(db: Session) -> dict[str, int]:
    course = db.query(Course).filter_by(slug="nvidia-anomaly-detection").one_or_none()
    if not course:
        course = Course(
            slug="nvidia-anomaly-detection",
            title="NVIDIA — Applications of AI for Anomaly Detection",
            vendor="NVIDIA Deep Learning Institute",
            description="Supervised XGBoost, unsupervised autoencoders, and GANs on KDD99/NSL-KDD network data.",
        )
        db.add(course)
        db.flush()

    root = Path(settings.course_materials_dir)
    counts = {"notebooks": 0, "slides": 0, "scripts": 0, "spans": 0}

    if db.query(User).count() == 0:
        db.add(User(handle="learner", display_name="Learner", tutor_provider="demo"))

    order = {
        "Lab1": 1,
        "Lab2": 2,
        "Lab3": 3,
        "Assessment": 4,
    }

    for nb_path in sorted((root / "notebooks").glob("*.ipynb")) if (root / "notebooks").exists() else []:
        _ingest_notebook(db, course.id, nb_path, order)
        counts["notebooks"] += 1

    slides_dir = root / "slides"
    if slides_dir.exists():
        for ppt in sorted(slides_dir.glob("*.ppt*")):
            _ingest_pptx(db, course.id, ppt)
            counts["slides"] += 1

    scripts_dir = root / "scripts"
    if scripts_dir.exists():
        for py in sorted(scripts_dir.glob("*.py")):
            text = py.read_text(errors="ignore")
            art = _artifact(db, course.id, "script", py, py.stem)
            db.query(SourceSpan).filter_by(artifact_id=art.id).delete()
            loc = {"source_type": "script", "file": py.name}
            db.add(
                SourceSpan(
                    sid=span_sid(art.sid, loc, "script", 0),
                    artifact_id=art.id,
                    locator=loc,
                    heading=py.name,
                    text=text[:20000],
                    cell_type="python",
                    evidence_type="COURSE_SOURCE",
                )
            )
            counts["scripts"] += 1

    for html in sorted(root.rglob("*.html")) if root.exists() else []:
        if "node_modules" in html.parts:
            continue
        raw = html.read_text(errors="ignore")
        art = _artifact(db, course.id, "html", html, html.stem)
        loc = {"source_type": "html", "file": html.name}
        db.add(
            SourceSpan(
                sid=span_sid(art.sid, loc, "html", 0),
                artifact_id=art.id,
                locator=loc,
                heading=html.name,
                text=raw[:20000],
                cell_type="html",
                evidence_type="COURSE_SOURCE",
            )
        )

    counts["spans"] = db.query(SourceSpan).count()
    _seed_graph(db)
    db.commit()
    return counts


def _relpath(path: Path) -> str:
    root = Path(settings.course_materials_dir).resolve()
    try:
        return str(path.resolve().relative_to(root)).replace("\\", "/")
    except ValueError:
        return path.name.replace("\\", "/")


def _artifact(db: Session, course_id: int, typ: str, path: Path, title: str) -> SourceArtifact:
    file = path.name
    sid = artifact_sid(_relpath(path))
    digest = content_sha256(path.read_bytes()) if path.exists() else ""
    art = db.query(SourceArtifact).filter_by(sid=sid).one_or_none()
    if not art:
        art = db.query(SourceArtifact).filter_by(file=file, source_type=typ).one_or_none()
    if not art:
        art = SourceArtifact(sid=sid, course_id=course_id, source_type=typ, file=file, title=title, content_sha256=digest)
        db.add(art)
        db.flush()
    else:
        art.sid = sid
        art.file = file
        art.title = title
        if digest:
            art.content_sha256 = digest
        db.flush()
    return art


def _ingest_notebook(db: Session, course_id: int, path: Path, order: dict[str, int]) -> None:
    raw = json.loads(path.read_text())
    title = path.stem
    for cell in raw.get("cells", []):
        if cell.get("cell_type") == "markdown":
            t = _src_join(cell.get("source"))
            if t.strip().startswith("# "):
                title = t.strip().splitlines()[0].lstrip("# ").strip()
                break
    art = _artifact(db, course_id, "notebook", path, title)
    nb = db.query(Notebook).filter_by(file=path.name).one_or_none()
    if not nb:
        nb = db.query(Notebook).filter_by(sid=art.sid).one_or_none()
    key = next((k for k in order if path.name.startswith(k)), path.name)
    if not nb:
        nb = Notebook(sid=art.sid, file=path.name, title=title, order_index=order.get(key, 99), overview=_overview(path.name))
        db.add(nb)
        db.flush()
    else:
        nb.sid = art.sid
        nb.title = title
        nb.overview = _overview(path.name)

    db.query(NotebookCell).filter_by(notebook_id=nb.id).delete()
    db.query(SourceSpan).filter_by(artifact_id=art.id).delete()
    db.flush()

    for i, cell in enumerate(raw.get("cells", [])):
        src = _src_join(cell.get("source"))
        outputs = _sanitize_outputs(cell.get("outputs") or [])
        ctype = cell.get("cell_type") or "markdown"
        dangerous = bool(DANGEROUS.search(src)) or src.strip().startswith("!") or "%%bash" in src
        pedagogy = pedagogy_for_cell(path.name, i, ctype, src)
        pedagogy["execution_blocked"] = True
        pedagogy["dangerous_commands"] = dangerous
        db.add(
            NotebookCell(
                notebook_id=nb.id,
                cell_index=i,
                cell_type=ctype,
                source=src,
                outputs=outputs,
                execution_count=cell.get("execution_count"),
                pedagogy=pedagogy,
            )
        )
        heading = ""
        if ctype == "markdown":
            for line in src.splitlines():
                if line.strip().startswith("#"):
                    heading = line.strip().lstrip("# ").strip()
                    break
        evidence = "COURSE_SOURCE"
        if outputs:
            evidence = "EXPECTED_RESULT"
        loc = {"source_type": "notebook", "file": path.name, "cell_index": i}
        db.add(
            SourceSpan(
                sid=span_sid(art.sid, loc, ctype, i),
                artifact_id=art.id,
                locator=loc,
                heading=heading or f"cell {i}",
                text=src[:15000],
                cell_type=ctype,
                evidence_type=evidence,
            )
        )


def _sanitize_outputs(outputs: list[dict]) -> list[dict]:
    kept = []
    for o in outputs:
        item = {"output_type": o.get("output_type")}
        if o.get("output_type") == "stream":
            t = o.get("text", "")
            item["text"] = "".join(t) if isinstance(t, list) else str(t)[:8000]
        elif o.get("output_type") in ("execute_result", "display_data"):
            data = o.get("data") or {}
            text = data.get("text/plain", "")
            item["text"] = "".join(text) if isinstance(text, list) else str(text)[:8000]
            item["has_image"] = any(k.startswith("image/") for k in data)
        elif o.get("output_type") == "error":
            item["text"] = "\n".join(o.get("evalue", []) if isinstance(o.get("evalue"), list) else [str(o.get("evalue", ""))])[:4000]
        kept.append(item)
    return kept


def _ingest_pptx(db: Session, course_id: int, path: Path) -> None:
    prs = Presentation(str(path))
    art = _artifact(db, course_id, "pptx", path, path.stem)
    db.query(SourceSpan).filter_by(artifact_id=art.id).delete()
    db.flush()
    for i, slide in enumerate(prs.slides, 1):
        texts: list[str] = []
        notes = ""
        tables = []
        for shape in slide.shapes:
            if shape.has_text_frame:
                t = "\n".join(p.text.strip() for p in shape.text_frame.paragraphs if p.text.strip())
                if t:
                    texts.append(t)
            if shape.has_table:
                rows = [[c.text.strip() for c in row.cells] for row in shape.table.rows]
                tables.append(rows)
            if shape.shape_type == MSO_SHAPE_TYPE.PICTURE:
                texts.append("[embedded image]")
        if slide.has_notes_slide:
            try:
                notes = slide.notes_slide.notes_text_frame.text.strip()
            except Exception:
                notes = ""
        body = "\n".join(texts)
        if tables:
            body += "\n\nTABLES:\n" + json.dumps(tables)[:8000]
        if notes:
            body += "\n\nNOTES:\n" + notes
        title = texts[0].split("\n")[0] if texts else f"Slide {i}"
        loc = {"source_type": "pptx", "file": path.name, "slide": i}
        db.add(
            SourceSpan(
                sid=span_sid(art.sid, loc, "slide", i),
                artifact_id=art.id,
                locator=loc,
                heading=title[:400],
                text=body[:20000],
                cell_type="slide",
                evidence_type="COURSE_SOURCE",
            )
        )


def _overview(filename: str) -> dict[str, Any]:
    presets = {
        "Lab1": {
            "purpose": "Detect intrusions with GPU-accelerated XGBoost on KDD99.",
            "why": "Labeled structured packet features; trees + GPUs iterate hyperparameters faster.",
            "prereqs": ["anomaly", "kdd99", "one-hot", "xgboost"],
            "outcome": "Binary and multi-class XGB, AUC, confusion matrix, feature importance, imbalance reflection.",
        },
        "Lab2": {
            "purpose": "Detect unlabeled/rare attacks with a deep autoencoder.",
            "why": "Zero-day and labeling cost break supervised-only workflows.",
            "prereqs": ["unsupervised", "autoencoder", "reconstruction-error", "minmax"],
            "outcome": "Reconstruction scores, thresholds, ROC, latent k-means for SME labeling.",
        },
        "Lab3": {
            "purpose": "Use a GAN trained on normals; D-score as anomaly signal.",
            "why": "When data may not be nicely Gaussian/correlated, adversarial training is the lab's alternative.",
            "prereqs": ["gan", "gan-loop", "normal-only-train"],
            "outcome": "G/D loop, percentile heuristic, confusion matrix you implement, GAN caveats.",
        },
        "Assessment": {
            "purpose": "Transfer XGB + AE skills to NSL-KDD with explicit accuracy gates.",
            "why": "Prove you can set parameters, build encoder/decoder, threshold, and defend metrics.",
            "prereqs": ["nsl-kdd", "multiclass", "assessment-gates"],
            "outcome": "Completed FIXME tasks without the platform secretly executing them.",
        },
    }
    key = next((k for k in presets if filename.startswith(k)), "Lab1")
    return presets[key]


def _seed_graph(db: Session) -> None:
    concepts = all_concepts()
    for c in concepts:
        row = db.get(Concept, c["id"])
        payload = {k: c[k] for k in ("name", "summary", "school", "engineer", "research", "analogy", "twin_id", "sources", "tags") if k in c}
        payload.setdefault("analogy", c.get("school") or "")
        if not row:
            db.add(Concept(id=c["id"], **payload))
        else:
            for k, v in payload.items():
                setattr(row, k, v)
    db.flush()
    db.query(ConceptEdge).delete()
    known = {c["id"] for c in concepts}
    for src, dst, rel in EDGES:
        if src in known and dst in known:
            db.add(ConceptEdge(src=src, dst=dst, rel=rel))
    db.query(Misconception).delete()
    for m in MISCONCEPTIONS:
        db.add(Misconception(**m))
    db.query(Question).delete()
    for q in generate_questions():
        db.add(
            Question(
                id=q["id"],
                kind=q["kind"],
                bloom=q.get("bloom", 1),
                concept_id=q["concept_id"],
                stem=q["stem"],
                options=q.get("options") or [],
                answer=q.get("answer"),
                explanation=q.get("explanation") or "",
                why_wrong=q.get("why_wrong") or {},
                source=q.get("source") or {},
                validated=q.get("validated", True),
            )
        )


NOTEBOOK_FLOW = LESSONS  # re-export for lessons API
