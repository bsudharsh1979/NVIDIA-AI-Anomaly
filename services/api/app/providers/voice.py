from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any

import httpx

from app.config import settings


class VoiceProvider(ABC):
    name: str

    @abstractmethod
    def health(self) -> dict[str, Any]: ...

    def tts(self, text: str) -> dict[str, Any]:
        return {"audio_b64": None, "detail": "TTS not synthesized in demo"}

    def transcribe(self, audio_b64: str) -> dict[str, Any]:
        return {"transcript": "", "detail": "STT not configured"}


class NoneVoice(VoiceProvider):
    name = "none"

    def health(self) -> dict[str, Any]:
        return {"id": "none", "status": "connected", "detail": "Text-only"}


class ElevenLabsVoiceProvider(VoiceProvider):
    name = "elevenlabs"

    def health(self) -> dict[str, Any]:
        if not settings.elevenlabs_api_key:
            return {"id": self.name, "status": "not_configured", "detail": "ELEVENLABS_API_KEY unset"}
        return {"id": self.name, "status": "configured", "detail": "Premium TTS; barge-in via client cancel"}

    def tts(self, text: str) -> dict[str, Any]:
        if not settings.elevenlabs_api_key:
            return {"audio_b64": None, "detail": "not configured"}
        vid = settings.elevenlabs_voice_id or "21m00Tcm4TlvDq8ikWAM"
        url = f"https://api.elevenlabs.io/v1/text-to-speech/{vid}"
        headers = {"xi-api-key": settings.elevenlabs_api_key, "Content-Type": "application/json"}
        with httpx.Client(timeout=60.0) as client:
            r = client.post(url, headers=headers, json={"text": text[:4000], "model_id": "eleven_monolingual_v1"})
            r.raise_for_status()
        import base64

        return {"audio_b64": base64.b64encode(r.content).decode(), "mime": "audio/mpeg"}


class SarvamVoiceProvider(VoiceProvider):
    name = "sarvam"

    def health(self) -> dict[str, Any]:
        if not settings.sarvam_api_key:
            return {"id": self.name, "status": "not_configured", "detail": "SARVAM_API_KEY unset — optional Indic voice/translation"}
        return {"id": self.name, "status": "configured", "detail": "Indic languages; keep NVIDIA terms in English"}

    def tts(self, text: str) -> dict[str, Any]:
        if not settings.sarvam_api_key:
            return {"audio_b64": None, "detail": "not configured"}
        headers = {"api-subscription-key": settings.sarvam_api_key, "Content-Type": "application/json"}
        with httpx.Client(timeout=60.0) as client:
            r = client.post(
                "https://api.sarvam.ai/text-to-speech",
                headers=headers,
                json={"inputs": [text[:500]], "target_language_code": "hi-IN", "speaker": "meera"},
            )
            r.raise_for_status()
            data = r.json()
        aud = (data.get("audios") or [None])[0]
        return {"audio_b64": aud, "mime": "audio/wav"}


class OpenAIRealtimeVoiceProvider(VoiceProvider):
    name = "openai_realtime"

    def health(self) -> dict[str, Any]:
        if not settings.openai_api_key:
            return {"id": self.name, "status": "not_configured", "detail": "Optional realtime adapter"}
        return {"id": self.name, "status": "configured", "detail": "Interface only — WebRTC session must be started by the client"}


def voice_from_id(pid: str) -> VoiceProvider:
    return {
        "elevenlabs": ElevenLabsVoiceProvider(),
        "sarvam": SarvamVoiceProvider(),
        "openai_realtime": OpenAIRealtimeVoiceProvider(),
    }.get(pid, NoneVoice())
