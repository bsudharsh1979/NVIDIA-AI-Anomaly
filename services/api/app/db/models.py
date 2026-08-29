from __future__ import annotations

from datetime import datetime
from typing import Any

from sqlalchemy import JSON, DateTime, Float, ForeignKey, Integer, String, Text, UniqueConstraint, func
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship


class Base(DeclarativeBase):
    pass


class User(Base):
    __tablename__ = "users"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    handle: Mapped[str] = mapped_column(String(80), unique=True, default="learner")
    display_name: Mapped[str] = mapped_column(String(120), default="Learner")
    tutor_provider: Mapped[str] = mapped_column(String(40), default="demo")
    voice_provider: Mapped[str] = mapped_column(String(40), default="none")
    research_mode: Mapped[bool] = mapped_column(default=False)
    explanation_depth: Mapped[str] = mapped_column(String(20), default="engineer")
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())


class Course(Base):
    __tablename__ = "courses"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    slug: Mapped[str] = mapped_column(String(80), unique=True)
    title: Mapped[str] = mapped_column(String(240))
    vendor: Mapped[str] = mapped_column(String(80), default="NVIDIA DLI")
    description: Mapped[str] = mapped_column(Text, default="")


class SourceArtifact(Base):
    __tablename__ = "source_artifacts"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    sid: Mapped[str] = mapped_column(String(40), unique=True, index=True)
    course_id: Mapped[int] = mapped_column(ForeignKey("courses.id"))
    source_type: Mapped[str] = mapped_column(String(40))  # notebook, pptx, pdf, script, image
    file: Mapped[str] = mapped_column(String(512), index=True)
    title: Mapped[str] = mapped_column(String(240), default="")
    content_sha256: Mapped[str] = mapped_column(String(64), default="")
    extra: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict)
    spans: Mapped[list[SourceSpan]] = relationship(back_populates="artifact")


class SourceSpan(Base):
    __tablename__ = "source_spans"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    sid: Mapped[str] = mapped_column(String(40), unique=True, index=True)
    artifact_id: Mapped[int] = mapped_column(ForeignKey("source_artifacts.id"), index=True)
    locator: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict)
    heading: Mapped[str] = mapped_column(String(400), default="")
    text: Mapped[str] = mapped_column(Text, default="")
    cell_type: Mapped[str] = mapped_column(String(40), default="")
    evidence_type: Mapped[str] = mapped_column(String(40), default="COURSE_SOURCE")
    embedding: Mapped[list[float] | None] = mapped_column(JSON, nullable=True)
    artifact: Mapped[SourceArtifact] = relationship(back_populates="spans")


class Notebook(Base):
    __tablename__ = "notebooks"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    sid: Mapped[str] = mapped_column(String(40), unique=True, index=True)
    file: Mapped[str] = mapped_column(String(512), unique=True)
    title: Mapped[str] = mapped_column(String(240))
    order_index: Mapped[int] = mapped_column(Integer, default=0)
    overview: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict)
    cells: Mapped[list[NotebookCell]] = relationship(back_populates="notebook")


class NotebookCell(Base):
    __tablename__ = "notebook_cells"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    notebook_id: Mapped[int] = mapped_column(ForeignKey("notebooks.id"), index=True)
    cell_index: Mapped[int] = mapped_column(Integer)
    cell_type: Mapped[str] = mapped_column(String(20))
    source: Mapped[str] = mapped_column(Text, default="")
    outputs: Mapped[list[Any]] = mapped_column(JSON, default=list)
    execution_count: Mapped[int | None] = mapped_column(Integer, nullable=True)
    pedagogy: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict)
    notebook: Mapped[Notebook] = relationship(back_populates="cells")
    __table_args__ = (UniqueConstraint("notebook_id", "cell_index"),)


class Concept(Base):
    __tablename__ = "concepts"
    id: Mapped[str] = mapped_column(String(80), primary_key=True)
    name: Mapped[str] = mapped_column(String(160), index=True)
    summary: Mapped[str] = mapped_column(Text, default="")
    school: Mapped[str] = mapped_column(Text, default="")
    engineer: Mapped[str] = mapped_column(Text, default="")
    research: Mapped[str] = mapped_column(Text, default="")
    analogy: Mapped[str] = mapped_column(Text, default="")
    twin_id: Mapped[str] = mapped_column(String(80), default="")
    sources: Mapped[list[dict[str, Any]]] = mapped_column(JSON, default=list)
    tags: Mapped[list[str]] = mapped_column(JSON, default=list)


class ConceptEdge(Base):
    __tablename__ = "concept_edges"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    src: Mapped[str] = mapped_column(ForeignKey("concepts.id"), index=True)
    dst: Mapped[str] = mapped_column(ForeignKey("concepts.id"), index=True)
    rel: Mapped[str] = mapped_column(String(40))


class Misconception(Base):
    __tablename__ = "misconceptions"
    id: Mapped[str] = mapped_column(String(80), primary_key=True)
    pair: Mapped[str] = mapped_column(String(160))
    belief: Mapped[str] = mapped_column(Text)
    distinction: Mapped[str] = mapped_column(Text)
    remediation: Mapped[str] = mapped_column(Text)
    sources: Mapped[list[dict[str, Any]]] = mapped_column(JSON, default=list)


class Question(Base):
    __tablename__ = "questions"
    id: Mapped[str] = mapped_column(String(80), primary_key=True)
    kind: Mapped[str] = mapped_column(String(40), index=True)
    bloom: Mapped[int] = mapped_column(Integer, default=1)
    concept_id: Mapped[str] = mapped_column(String(80), index=True)
    stem: Mapped[str] = mapped_column(Text)
    options: Mapped[list[Any]] = mapped_column(JSON, default=list)
    answer: Mapped[Any] = mapped_column(JSON)
    explanation: Mapped[str] = mapped_column(Text, default="")
    why_wrong: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict)
    source: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict)
    validated: Mapped[bool] = mapped_column(default=True)


class MasteryState(Base):
    __tablename__ = "mastery_states"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    concept_id: Mapped[str] = mapped_column(String(80), index=True)
    score: Mapped[float] = mapped_column(Float, default=0.0)
    confidence: Mapped[float] = mapped_column(Float, default=0.3)
    attempts: Mapped[int] = mapped_column(Integer, default=0)
    correct: Mapped[int] = mapped_column(Integer, default=0)
    teachback: Mapped[float] = mapped_column(Float, default=0.0)
    hints: Mapped[int] = mapped_column(Integer, default=0)
    last_reviewed: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    next_review: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    stability: Mapped[float] = mapped_column(Float, default=0.4)
    difficulty: Mapped[float] = mapped_column(Float, default=5.0)
    misconception_tags: Mapped[list[str]] = mapped_column(JSON, default=list)
    evidence: Mapped[list[dict[str, Any]]] = mapped_column(JSON, default=list)
    __table_args__ = (UniqueConstraint("user_id", "concept_id"),)


class QuestionAttempt(Base):
    __tablename__ = "question_attempts"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    question_id: Mapped[str] = mapped_column(ForeignKey("questions.id"))
    response: Mapped[Any] = mapped_column(JSON)
    correct: Mapped[bool] = mapped_column(default=False)
    latency_ms: Mapped[int] = mapped_column(Integer, default=0)
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())


class ReviewItem(Base):
    __tablename__ = "review_items"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    question_id: Mapped[str] = mapped_column(String(80))
    concept_id: Mapped[str] = mapped_column(String(80))
    due: Mapped[datetime] = mapped_column(DateTime, index=True)
    reason: Mapped[str] = mapped_column(String(80), default="schedule")


class TutorSession(Base):
    __tablename__ = "tutor_sessions"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    mode: Mapped[str] = mapped_column(String(20), default="course")
    provider: Mapped[str] = mapped_column(String(40), default="demo")
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
    messages: Mapped[list[TutorMessage]] = relationship(back_populates="session")


class TutorMessage(Base):
    __tablename__ = "tutor_messages"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    session_id: Mapped[int] = mapped_column(ForeignKey("tutor_sessions.id"), index=True)
    role: Mapped[str] = mapped_column(String(20))
    content: Mapped[str] = mapped_column(Text)
    citations: Mapped[list[Any]] = mapped_column(JSON, default=list)
    evidence_type: Mapped[str] = mapped_column(String(40), default="TUTOR_INTERPRETATION")
    telemetry: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict)
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
    session: Mapped[TutorSession] = relationship(back_populates="messages")


class LearnerPrediction(Base):
    __tablename__ = "learner_predictions"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    twin_id: Mapped[str] = mapped_column(String(80))
    prompt: Mapped[str] = mapped_column(Text)
    predicted: Mapped[Any] = mapped_column(JSON)
    observed: Mapped[Any] = mapped_column(JSON, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())


class TwinRun(Base):
    __tablename__ = "twin_runs"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    twin_id: Mapped[str] = mapped_column(String(80), index=True)
    controls: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict)
    state: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict)
    evidence_type: Mapped[str] = mapped_column(String(40), default="SIMULATED_RESULT")
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())


class Experiment(Base):
    __tablename__ = "experiments"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    name: Mapped[str] = mapped_column(String(200))
    kind: Mapped[str] = mapped_column(String(40), default="import")
    metadata_: Mapped[dict[str, Any]] = mapped_column("metadata", JSON, default=dict)
    raw: Mapped[Any] = mapped_column(JSON)
    metrics: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict)
    evidence_type: Mapped[str] = mapped_column(String(40), default="ACTUAL_RUN")
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())


class EvidenceArtifact(Base):
    __tablename__ = "evidence_artifacts"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    experiment_id: Mapped[int | None] = mapped_column(ForeignKey("experiments.id"), nullable=True)
    evidence_type: Mapped[str] = mapped_column(String(40))
    payload: Mapped[Any] = mapped_column(JSON)


class ProviderTrace(Base):
    __tablename__ = "provider_traces"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    provider: Mapped[str] = mapped_column(String(40))
    model: Mapped[str] = mapped_column(String(120), default="")
    feature: Mapped[str] = mapped_column(String(80), default="tutor")
    input_tokens: Mapped[int] = mapped_column(Integer, default=0)
    output_tokens: Mapped[int] = mapped_column(Integer, default=0)
    latency_ms: Mapped[float] = mapped_column(Float, default=0)
    ttft_ms: Mapped[float | None] = mapped_column(Float, nullable=True)
    tpot_ms: Mapped[float | None] = mapped_column(Float, nullable=True)
    cost_usd: Mapped[float] = mapped_column(Float, default=0)
    extra: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict)
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())


class Note(Base):
    __tablename__ = "notes"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    target: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict)
    body: Mapped[str] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())


class Bookmark(Base):
    __tablename__ = "bookmarks"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    target: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict)
    label: Mapped[str] = mapped_column(String(200), default="")
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())


class LessonProgress(Base):
    __tablename__ = "lesson_progress"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    lesson_id: Mapped[str] = mapped_column(String(80), index=True)
    step: Mapped[str] = mapped_column(String(40), default="explain")
    data: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict)
    __table_args__ = (UniqueConstraint("user_id", "lesson_id"),)


class ResumeState(Base):
    __tablename__ = "resume_state"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), unique=True)
    summary: Mapped[str] = mapped_column(Text, default="")
    route: Mapped[str] = mapped_column(String(120), default="/")
    payload: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict)
    updated_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now(), onupdate=func.now())
