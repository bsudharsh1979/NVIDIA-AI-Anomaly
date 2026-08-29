"""Pluggable model providers. Core app never imports a vendor SDK at module top-level for required path."""

from __future__ import annotations

import time
from abc import ABC, abstractmethod
from typing import Any

import httpx

from app.config import settings
from app.retrieval.search import search_spans


class TutorModelProvider(ABC):
    name: str

    @abstractmethod
    def health(self) -> dict[str, Any]: ...

    @abstractmethod
    def complete(self, messages: list[dict], *, system: str, extra: dict | None = None) -> dict[str, Any]: ...


class DemoProvider(TutorModelProvider):
    name = "demo"

    def health(self) -> dict[str, Any]:
        return {"id": self.name, "status": "connected", "detail": "Offline retrieval tutor (no API key)"}

    def complete(self, messages: list[dict], *, system: str, extra: dict | None = None) -> dict[str, Any]:
        t0 = time.perf_counter()
        question = next((m["content"] for m in reversed(messages) if m["role"] == "user"), "")
        db = extra.get("db") if extra else None
        hits = search_spans(db, question, k=5) if db is not None else []
        mode = extra.get("mode", "course") if extra else "course"
        if not hits:
            text = (
                "This is not established by the supplied course material."
                if mode == "course"
                else "No local spans matched; enable Research Mode with a Perplexity key for EXTERNAL_RESEARCH."
            )
            citations = []
        else:
            bits = []
            for h in hits[:3]:
                loc = h["locator"]
                bits.append(f"- {h['heading']}: {h['snippet'][:280]}")
            text = (
                "Grounded in COURSE_SOURCE (retrieval). I am the demo tutor — concise first.\n\n"
                + "\n".join(bits)
                + "\n\nAsk for simpler / deeper / show source / quiz me / show digital twin."
            )
            if mode == "course":
                text += "\n\nCourse Mode: I will not replace this with web knowledge."
            citations = hits
        ms = (time.perf_counter() - t0) * 1000
        return {
            "text": text,
            "citations": citations,
            "evidence_type": "TUTOR_INTERPRETATION",
            "telemetry": {
                "provider": self.name,
                "model": "demo-retriever",
                "input_tokens": max(1, len(question) // 4),
                "output_tokens": max(1, len(text) // 4),
                "latency_ms": round(ms, 1),
                "ttft_ms": round(ms * 0.2, 1),
                "tpot_ms": None,
                "tokens_per_sec": None,
            },
        }


class OpenAICompatibleProvider(TutorModelProvider):
    def __init__(self, name: str, base_url: str, api_key: str, model: str, header_name: str = "Authorization"):
        self.name = name
        self.base_url = base_url.rstrip("/")
        self.api_key = api_key
        self.model = model
        self.header_name = header_name

    def health(self) -> dict[str, Any]:
        if not self.api_key or not self.base_url:
            return {"id": self.name, "status": "not_configured", "detail": "Missing key or base URL"}
        try:
            headers = self._headers()
            with httpx.Client(timeout=4.0) as client:
                r = client.get(f"{self.base_url}/models", headers=headers)
            if r.status_code < 500:
                return {"id": self.name, "status": "connected" if r.status_code < 400 else "offline", "detail": f"HTTP {r.status_code}"}
            return {"id": self.name, "status": "offline", "detail": f"HTTP {r.status_code}"}
        except Exception as e:
            return {"id": self.name, "status": "offline", "detail": str(e)[:200]}

    def _headers(self) -> dict[str, str]:
        if self.header_name == "Authorization":
            return {"Authorization": f"Bearer {self.api_key}", "Content-Type": "application/json"}
        return {self.header_name: self.api_key, "Content-Type": "application/json", "Authorization": f"Bearer {self.api_key}"}

    def complete(self, messages: list[dict], *, system: str, extra: dict | None = None) -> dict[str, Any]:
        t0 = time.perf_counter()
        payload = {
            "model": self.model,
            "messages": [{"role": "system", "content": system}, *messages],
            "temperature": 0.2,
        }
        with httpx.Client(timeout=60.0) as client:
            r = client.post(f"{self.base_url}/chat/completions", headers=self._headers(), json=payload)
            r.raise_for_status()
            data = r.json()
        text = data["choices"][0]["message"]["content"]
        usage = data.get("usage") or {}
        ms = (time.perf_counter() - t0) * 1000
        in_t = usage.get("prompt_tokens") or 0
        out_t = usage.get("completion_tokens") or 0
        return {
            "text": text,
            "citations": (extra or {}).get("citations") or [],
            "evidence_type": "TUTOR_INTERPRETATION",
            "telemetry": {
                "provider": self.name,
                "model": self.model,
                "input_tokens": in_t,
                "output_tokens": out_t,
                "latency_ms": round(ms, 1),
                "ttft_ms": None,
                "tpot_ms": round(ms / max(1, out_t), 2) if out_t else None,
                "tokens_per_sec": round(out_t / (ms / 1000), 2) if ms else None,
            },
        }


class OpenAIProvider(OpenAICompatibleProvider):
    def __init__(self) -> None:
        super().__init__("openai", settings.openai_base_url, settings.openai_api_key, settings.openai_model)


class NvidiaNIMProvider(OpenAICompatibleProvider):
    def __init__(self) -> None:
        base = settings.nim_base_url or "https://integrate.api.nvidia.com/v1"
        super().__init__("nvidia_nim", base, settings.nvidia_api_key, settings.nvidia_nim_model)


def provider_from_id(pid: str) -> TutorModelProvider:
    if pid == "openai":
        return OpenAIProvider()
    if pid == "nvidia_nim":
        return NvidiaNIMProvider()
    return DemoProvider()
