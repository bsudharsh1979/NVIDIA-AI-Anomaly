# Launch runbook — Anomaly Twin Academy

Not affiliated with or endorsed by NVIDIA. `course-materials/` is bring-your-own personal-use DLI content.

## Local

```bash
python3 -m pip install -r services/api/requirements.txt
python3 -m pip install -e services/twin-engine
PYTHONPATH=services/api:services/twin-engine python3 -m uvicorn app.main:app --app-dir services/api --port 8000
# other terminal
cd apps/web && npm install && npm run dev
```

Open http://localhost:3000 — Demo works with no keys.

## Live (Modal profile `gamgn`)

- API: https://gamgn--anomaly-twin-academy-api-fastapi-app.modal.run
- Web: https://gamgn--anomaly-twin-academy-web-web.modal.run

After first verify, redeploy with `MODAL_MIN_CONTAINERS=0` (the file default) so idle apps do not hold a warm container.

## Modal (profile `gamgn`)

Create secret `academy-env` (empty keys are fine; add NIM / ElevenLabs / Perplexity to enhance):

```bash
modal profile activate gamgn
modal secret create academy-env --force
```

Deploy API first, then web with the printed API URL:

```bash
MODAL_MIN_CONTAINERS=1 modal deploy deploy/modal/modal_app.py
NEXT_PUBLIC_API_BASE=<api URL from step 1> MODAL_MIN_CONTAINERS=1 modal deploy deploy/modal/modal_web.py
```

To stay inside a small credit allowance after verify, redeploy with `MODAL_MIN_CONTAINERS=0` (default). Keep `MODAL_MAX_CONTAINERS=1` while SQLite is the store.

## Live verify

```bash
API=<api URL>
WEB=<web URL>
curl -s "$API/api/notebooks" | python3 -c "import json,sys; print(json.load(sys.stdin)[0]['id'])"
# detail by returned id twice — ids must match
curl -s "$API/api/notebooks/<id>" | python3 -c "import json,sys; print(json.load(sys.stdin)['id'])"
curl -s "$API/api/notebooks/Lab1-Anomaly%20Detection%20in%20Network%20Data%20using%20GPU-Accelerated%20XGBoost.ipynb" | head
curl -s "$API/api/notebooks/<id>/walkthrough"
curl -s "$API/api/notebooks/<id>/walkthrough?depth=expert" | python3 -c "import json,sys; print(json.load(sys.stdin)['depth'])"
curl -s "$API/api/voice/status"
curl -s -o /dev/null -w "%{http_code}\n" "$WEB/notebooks"
```

## 5-step demo

1. Open the web app and continue with Demo (or NIM if configured).
2. Take the diagnostic on Practice.
3. Open the class-imbalance twin, write a prediction, run.
4. Open Lab 1 Notebook Studio, play the simple lecture, toggle Expert.
5. Finish in Assessment arena: hypothesize, simulate, recommend, defend.
