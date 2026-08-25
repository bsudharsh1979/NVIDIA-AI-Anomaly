.PHONY: demo test ingest
demo:
	bash scripts/dev.sh
test:
	PYTHONPATH=services/api:services/twin-engine python3 -m pytest tests -q
ingest:
	PYTHONPATH=services/api:services/twin-engine python3 -c "from app.db.session import SessionLocal, init_db; from app.ingest.pipeline import ingest_all; init_db(); db=SessionLocal(); print(ingest_all(db))"
