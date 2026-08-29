"""Modal API: Anomaly Twin Academy. Pin to one container while SQLite is the store."""

from __future__ import annotations

import os
from pathlib import Path

import modal


def _local_repo_root() -> Path | None:
    p = Path(__file__).resolve()
    try:
        root = p.parents[2]
    except IndexError:
        return None
    if (root / "services").exists() and (root / "course-materials").exists():
        return root
    return None


ROOT = _local_repo_root()

image = modal.Image.debian_slim(python_version="3.12").pip_install(
    "fastapi>=0.115.0",
    "uvicorn[standard]>=0.30.0",
    "pydantic>=2.7.0",
    "pydantic-settings>=2.2.0",
    "sqlalchemy>=2.0.30",
    "python-multipart>=0.0.9",
    "httpx>=0.27.0",
    "nbformat>=5.10.0",
    "python-pptx>=0.6.23",
    "numpy>=1.26.0",
    "python-dotenv>=1.0.1",
    "sse-starlette>=2.1.0",
    "websockets>=12.0",
)
if ROOT is not None:
    image = image.add_local_dir(str(ROOT / "services"), remote_path="/root/services").add_local_dir(
        str(ROOT / "course-materials"), remote_path="/root/course-materials"
    )

app = modal.App("anomaly-twin-academy-api")

min_containers = int(os.environ.get("MODAL_MIN_CONTAINERS", "0"))
max_containers = int(os.environ.get("MODAL_MAX_CONTAINERS", "1"))


@app.function(
    image=image,
    secrets=[modal.Secret.from_name("academy-env", required_keys=[])],
    min_containers=min_containers,
    max_containers=max_containers,
    scaledown_window=300,
)
@modal.concurrent(max_inputs=100)
@modal.asgi_app()
def fastapi_app():
    import sys

    os.environ.setdefault("COURSE_MATERIALS_DIR", "/root/course-materials")
    Path("/root/data").mkdir(parents=True, exist_ok=True)
    os.environ.setdefault("DATABASE_URL", "sqlite:////root/data/academy.db")
    sys.path.insert(0, "/root/services/twin-engine")
    sys.path.insert(0, "/root/services/api")
    from app.main import app as inner

    return inner
