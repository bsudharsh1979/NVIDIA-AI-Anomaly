from collections.abc import Generator

from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker

from app.config import settings
from app.db.models import Base

connect_args = {"check_same_thread": False} if settings.database_url.startswith("sqlite") else {}
engine = create_engine(settings.database_url, connect_args=connect_args, future=True)
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False, future=True)


def _migrate_sqlite() -> None:
    if not settings.database_url.startswith("sqlite"):
        return
    alters = [
        ("source_artifacts", "sid", "VARCHAR(40)"),
        ("source_artifacts", "content_sha256", "VARCHAR(64)"),
        ("source_spans", "sid", "VARCHAR(40)"),
        ("notebooks", "sid", "VARCHAR(40)"),
        ("concepts", "analogy", "TEXT"),
    ]
    with engine.begin() as conn:
        tables = {r[0] for r in conn.exec_driver_sql("SELECT name FROM sqlite_master WHERE type='table'")}
        for table, col, typ in alters:
            if table not in tables:
                continue
            existing = {r[1] for r in conn.exec_driver_sql(f"PRAGMA table_info({table})")}
            if col not in existing:
                conn.exec_driver_sql(f"ALTER TABLE {table} ADD COLUMN {col} {typ}")


def init_db() -> None:
    Base.metadata.create_all(engine)
    _migrate_sqlite()


def get_db() -> Generator[Session, None, None]:
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
