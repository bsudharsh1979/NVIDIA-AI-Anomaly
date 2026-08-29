from app.db import models  # noqa: F401
from app.db.session import engine
from app.db.models import Base

def upgrade() -> None:
    Base.metadata.create_all(engine)
