"""Optional WebSocket echo of TwinState for Kit subscribers."""

from __future__ import annotations

import asyncio
import json

from twin_engine import PRESETS, TwinControls, run_twin


async def handler(ws) -> None:  # pragma: no cover
    await ws.send(json.dumps({"hello": "omniverse-bridge", "evidence_type": "SIMULATED_RESULT"}))
    async for msg in ws:
        data = json.loads(msg)
        tid = data.get("scenario", "class-imbalance")
        state = run_twin(TwinControls(scenario=tid, params=data.get("params") or PRESETS[tid]))
        await ws.send(state.model_dump_json())


def main() -> None:
    print("Use FastAPI /api/v1/twins/stream — this module is a standalone sketch.")


if __name__ == "__main__":
    main()
