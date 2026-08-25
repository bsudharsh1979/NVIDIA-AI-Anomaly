import os
from pathlib import Path

# Isolate test DB before app import in test_api (that file sets env in-process).
os.environ.setdefault("DATABASE_URL", f"sqlite:///{Path('/tmp/academy-test.db')}")
