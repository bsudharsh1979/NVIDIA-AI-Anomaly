# Anomaly Twin Academy

Personalized technical learning for **NVIDIA DLI — Applications of AI for Anomaly Detection**.

This is not a PDF chatbot. The loop is **Learn → Predict → Experiment → Observe → Explain → Diagnose → Practice → Prove mastery**, grounded in the notebooks and slides under `course-materials/`.

First launch asks: **which API do you want?** Demo (offline), OpenAI, or NVIDIA NIM. Voice (ElevenLabs / Sarvam / OpenAI Realtime) and Perplexity stay optional.

## Screenshots (run locally)

Open `http://localhost:3000` after the five-minute launch. You should see the provider picker, then a dashboard answering what you know / forget / learn next.

```mermaid
flowchart LR
  subgraph web [apps/web Next.js]
    UI[Dashboard Tutor Notebooks Twins]
  end
  subgraph api [services/api FastAPI]
    Ingest[Ingest PPTX+IPYNB]
    Graph[Concept graph]
    Tutor[Tutor providers]
    Twin[TwinStateEngine]
  end
  subgraph extra [Optional]
    OV[Omniverse bridge]
    NIM[NVIDIA NIM]
    OAI[OpenAI]
  end
  UI --> api
  Ingest --> Graph
  Graph --> Tutor
  Twin --> UI
  Twin --> OV
  Tutor --> NIM
  Tutor --> OAI
```

## Five-minute local launch (no GPU, no paid API)

```bash
python3 -m pip install -r services/api/requirements.txt
python3 -m pip install -e services/twin-engine
cd apps/web && npm install && cd ../..
# terminal 1
PYTHONPATH=services/api:services/twin-engine python3 -m uvicorn app.main:app --app-dir services/api --port 8000
# terminal 2
cd apps/web && npm run dev
```

Or `bash scripts/dev.sh`. Compose: `docker compose up --build`.

Visit `http://localhost:3000`. Choose **Demo**. Take the diagnostic. Run the class-imbalance twin. Open Lab 1 in Notebook Studio.

## Course ingestion

On API boot, notebooks, PPTX, and preprocess scripts are parsed **without execution**. Locators look like `{ "source_type": "notebook", "file": "…ipynb", "cell_index": 42 }`.

## AI tutor

`TutorModelProvider` with Demo / OpenAI / NVIDIA NIM. Course Mode refuses unsupported claims. Research Mode labels `EXTERNAL_RESEARCH`. Each answer can expand **How this answer was served** (tokens, latency).

## Digital twins

Twelve educational simulations (feature pipeline, imbalance, GPU XGBoost, autoencoder, ROC threshold, GAN training/detector, method compare, latent clusters, assessment, SOC incident desk, risk radar). Output is always `SIMULATED_RESULT`.

Audio lectures: simple (default) and expert walkthroughs with a first-mention glossary, stage cell-ranges, and `POST /voice/tts` with `clip:false`.

## Omniverse

This repo had **no** Kit application. See `docs/omniverse-repo-analysis.md`. Web twins are the product; `services/omniverse-bridge` streams TwinState JSON.

## Voice

Optional ElevenLabs TTS, Sarvam Indic, OpenAI Realtime adapter. Interrupt = client abort (tutor Stop button).

## Experiment importer

JSON/CSV/Prometheus text → `ACTUAL_RUN`. Compare workbench flags confounders (e.g. gpu_count).

## Evidence model

COURSE_SOURCE · EXPECTED_RESULT · SIMULATED_RESULT · ACTUAL_RUN · TUTOR_INTERPRETATION · EXTERNAL_RESEARCH

## Testing

```bash
PYTHONPATH=services/api:services/twin-engine python3 -m pytest tests -q
```

## Deployment

- Web: Vercel (`apps/web`, `API_PROXY` to the API)
- Live: [API](https://gamgn--anomaly-twin-academy-api-fastapi-app.modal.run) · [Web](https://gamgn--anomaly-twin-academy-web-web.modal.run)
- Redeploy: Modal — `docs/LAUNCH.md` (`anomaly-twin-academy-api`, `anomaly-twin-academy-web`)
- NVIDIA runtime: `deploy/nvidia` (NIM / NVCF / Omniverse — not required for class)

Original DLI README: `course-materials/NVIDIA-COURSE-README.md`.
