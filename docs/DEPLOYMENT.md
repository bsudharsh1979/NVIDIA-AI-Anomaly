# Deployment

Local: `scripts/dev.sh` or Compose.

Vercel: set root `apps/web`, env `API_PROXY` unused on Vercel — set `NEXT_PUBLIC_API_URL` to the public API.

Modal: `deploy/modal/app.py` wraps uvicorn.

NVIDIA: NIM/Omniverse/NVCF under `deploy/nvidia`.
