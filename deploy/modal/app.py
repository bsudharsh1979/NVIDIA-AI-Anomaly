"""Modal burst API (optional). App also runs as plain uvicorn."""

import modal

image = modal.Image.debian_slim(python_version="3.12").pip_install(
    "fastapi", "uvicorn", "sqlalchemy", "pydantic", "pydantic-settings", "nbformat", "python-pptx", "numpy", "httpx", "python-multipart"
)
app = modal.App("anomaly-twin-academy")


@app.function(image=image)
@modal.asgi_app()
def fastapi_app():
    from app.main import app as inner

    return inner
