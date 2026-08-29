# Deployment

Local: `scripts/dev.sh` or Compose.

Vercel: set root `apps/web`, env `API_PROXY` unused on Vercel — set `NEXT_PUBLIC_API_URL` to the public API.

Modal: see `docs/LAUNCH.md`. Apps are `anomaly-twin-academy-api` (`deploy/modal/modal_app.py`) and `anomaly-twin-academy-web` (`deploy/modal/modal_web.py`). Pin `MODAL_MAX_CONTAINERS=1` while SQLite is the store.

NVIDIA: NIM/Omniverse/NVCF under `deploy/nvidia`.
