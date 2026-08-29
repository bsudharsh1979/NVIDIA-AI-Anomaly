"""Modal web: Next.js standalone on port 3000."""

from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

import modal

ROOT = Path(__file__).resolve().parents[2]
API_BASE = os.environ.get("NEXT_PUBLIC_API_BASE", "").strip()
if not API_BASE:
    sys.exit("NEXT_PUBLIC_API_BASE must be set to the live API URL before deploying modal_web.py")

min_containers = int(os.environ.get("MODAL_MIN_CONTAINERS", "0"))
max_containers = int(os.environ.get("MODAL_MAX_CONTAINERS", "1"))


def _build_web() -> None:
    web = ROOT / "apps" / "web"
    env = {**os.environ, "NEXT_PUBLIC_API_BASE": API_BASE, "NEXT_TELEMETRY_DISABLED": "1"}
    subprocess.check_call(["npm", "ci"], cwd=web, env=env)
    subprocess.check_call(["npm", "run", "build"], cwd=web, env=env)
    standalone = web / ".next" / "standalone"
    static_src = web / ".next" / "static"
    public_src = web / "public"
    for dest_parent in (standalone / ".next", standalone / "apps" / "web" / ".next"):
        dest_parent.mkdir(parents=True, exist_ok=True)
        if static_src.exists():
            subprocess.check_call(["cp", "-a", str(static_src), str(dest_parent / "static")])
    for dest_public in (standalone / "public", standalone / "apps" / "web" / "public"):
        dest_public.parent.mkdir(parents=True, exist_ok=True)
        if public_src.exists():
            subprocess.check_call(["cp", "-a", str(public_src), str(dest_public)])


# Bake the standalone tree into the image at build time.
_build_web()

image = (
    modal.Image.from_registry("node:22-bookworm-slim")
    .dockerfile_commands(["RUN apt-get update && apt-get install -y --no-install-recommends python3 && rm -rf /var/lib/apt/lists/*"])
    .add_local_dir(str(ROOT / "apps" / "web" / ".next" / "standalone"), remote_path="/web")
)

app = modal.App("anomaly-twin-academy-web")


@app.function(
    image=image,
    secrets=[modal.Secret.from_name("academy-env", required_keys=[])],
    min_containers=min_containers,
    max_containers=max_containers,
    scaledown_window=300,
)
@modal.concurrent(max_inputs=100)
@modal.web_server(port=3000)
def web():
    import subprocess as sp

    os.chdir("/web")
    # Next standalone server.js may live at /web/server.js or /web/apps/web/server.js
    server = "/web/apps/web/server.js" if Path("/web/apps/web/server.js").exists() else "/web/server.js"
    sp.Popen(["node", server], env={**os.environ, "PORT": "3000", "HOSTNAME": "0.0.0.0"})
