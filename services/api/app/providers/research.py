from __future__ import annotations

from typing import Any

import httpx

from app.config import settings


class PerplexityResearchProvider:
    name = "perplexity"

    def health(self) -> dict[str, Any]:
        if not settings.perplexity_api_key:
            return {"id": self.name, "status": "not_configured", "detail": "PERPLEXITY_API_KEY unset"}
        return {"id": self.name, "status": "configured", "detail": "Used only in Research Mode"}

    def search(self, query: str) -> dict[str, Any]:
        if not settings.perplexity_api_key:
            return {
                "text": "Perplexity is not configured.",
                "citations": [],
                "evidence_type": "EXTERNAL_RESEARCH",
            }
        headers = {"Authorization": f"Bearer {settings.perplexity_api_key}", "Content-Type": "application/json"}
        payload = {
            "model": "sonar",
            "messages": [
                {"role": "system", "content": "Cite sources. This is supplementary to an NVIDIA DLI anomaly-detection course."},
                {"role": "user", "content": query},
            ],
        }
        with httpx.Client(timeout=45.0) as client:
            r = client.post("https://api.perplexity.ai/chat/completions", headers=headers, json=payload)
            r.raise_for_status()
            data = r.json()
        text = data["choices"][0]["message"]["content"]
        return {"text": text, "citations": data.get("citations") or [], "evidence_type": "EXTERNAL_RESEARCH"}
