import os
from pathlib import Path

db = Path("/tmp/academy-test.db")
for extra in (db, Path(str(db) + "-wal"), Path(str(db) + "-shm")):
    if extra.exists():
        extra.unlink()
os.environ["DATABASE_URL"] = f"sqlite:///{db}"
