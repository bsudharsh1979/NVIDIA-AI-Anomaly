from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any

import httpx

from app.config import settings


def prepare_tts_text(text: str, *, clip: bool = True, limit: int = 4000) -> str:
    """Prepare text for a TTS vendor.

    clip=false must NEVER shorten text. A prior tutor heuristic truncated walkthroughs
    around 520 characters; regression tests lock this contract.
    """
    if text is None:
        return ""
    if clip:
        return text[:limit]
    return text


class VoiceProvider(ABC):
    name: str

    @abstractmethod
    def health(self) -> dict[str, Any]: ...

    def tts(self, text: str, *, clip: bool = True, language: str = "en") -> dict[str, Any]:
        return {"audio_b64": None, "detail": "TTS not synthesized in demo", "clip": clip, "chars": len(text or "")}

    def transcribe(self, audio_b64: str, *, language: str = "en") -> dict[str, Any]:
        return {"transcript": "", "detail": "STT not configured"}


class NoneVoice(VoiceProvider):
    name = "none"

    def health(self) -> dict[str, Any]:
        return {"id": "none", "status": "connected", "detail": "Browser speechSynthesis fallback / text-only"}


class ElevenLabsVoiceProvider(VoiceProvider):
    name = "elevenlabs"

    def health(self) -> dict[str, Any]:
        if not settings.elevenlabs_api_key:
            return {"id": self.name, "status": "not_configured", "detail": "ELEVENLABS_API_KEY unset"}
        return {"id": self.name, "status": "configured", "detail": "Narration TTS; stability 0.55, speed 0.93"}

    def tts(self, text: str, *, clip: bool = True, language: str = "en") -> dict[str, Any]:
        if not settings.elevenlabs_api_key:
            return {"audio_b64": None, "detail": "not configured", "clip": clip, "chars": len(text or "")}
        payload_text = prepare_tts_text(text, clip=clip, limit=4000)
        vid = settings.elevenlabs_voice_id or "21m00Tcm4TlvDq8ikWAM"
        url = f"https://api.elevenlabs.io/v1/text-to-speech/{vid}"
        headers = {"xi-api-key": settings.elevenlabs_api_key, "Content-Type": "application/json"}
        body = {
            "text": payload_text,
            "model_id": "eleven_multilingual_v2",
            "voice_settings": {"stability": 0.55, "similarity_boost": 0.75, "style": 0.35, "use_speaker_boost": True},
        }
        with httpx.Client(timeout=90.0) as client:
            r = client.post(url, headers=headers, json=body)
            r.raise_for_status()
        import base64

        return {
            "audio_b64": base64.b64encode(r.content).decode(),
            "mime": "audio/mpeg",
            "clip": clip,
            "chars": len(payload_text),
            "provider": self.name,
            "voice_settings": {"stability": 0.55, "speed": 0.93},
        }

    def transcribe(self, audio_b64: str, *, language: str = "en") -> dict[str, Any]:
        if not settings.elevenlabs_api_key:
            return {"transcript": "", "detail": "not configured"}
        return {"transcript": "", "detail": "Upload STT is optional; use browser speech recognition if unset"}


class SarvamVoiceProvider(VoiceProvider):
    name = "sarvam"

    def health(self) -> dict[str, Any]:
        if not settings.sarvam_api_key:
            return {"id": self.name, "status": "not_configured", "detail": "SARVAM_API_KEY unset — optional Indic voice"}
        return {"id": self.name, "status": "configured", "detail": "Indic languages; keep NVIDIA terms in English"}

    def tts(self, text: str, *, clip: bool = True, language: str = "hi-IN") -> dict[str, Any]:
        if not settings.sarvam_api_key:
            return {"audio_b64": None, "detail": "not configured", "clip": clip, "chars": len(text or "")}
        payload_text = prepare_tts_text(text, clip=clip, limit=500)
        headers = {"api-subscription-key": settings.sarvam_api_key, "Content-Type": "application/json"}
        with httpx.Client(timeout=60.0) as client:
            r = client.post(
                "https://api.sarvam.ai/text-to-speech",
                headers=headers,
                json={"inputs": [payload_text], "target_language_code": language or "hi-IN", "speaker": "meera"},
            )
            r.raise_for_status()
            data = r.json()
        aud = (data.get("audios") or [None])[0]
        return {"audio_b64": aud, "mime": "audio/wav", "clip": clip, "chars": len(payload_text), "provider": self.name}


class OpenAIRealtimeVoiceProvider(VoiceProvider):
    name = "openai_realtime"

    def health(self) -> dict[str, Any]:
        if not settings.openai_api_key:
            return {"id": self.name, "status": "not_configured", "detail": "Optional realtime adapter"}
        return {"id": self.name, "status": "configured", "detail": "Interface only — WebRTC session must be started by the client"}


def voice_from_id(pid: str | None) -> VoiceProvider:
    pid = (pid or "auto").lower()
    if pid in ("auto",):
        if settings.elevenlabs_api_key:
            return ElevenLabsVoiceProvider()
        if settings.sarvam_api_key:
            return SarvamVoiceProvider()
        return NoneVoice()
    return {
        "elevenlabs": ElevenLabsVoiceProvider(),
        "sarvam": SarvamVoiceProvider(),
        "openai_realtime": OpenAIRealtimeVoiceProvider(),
        "nim": NoneVoice(),
        "demo": NoneVoice(),
    }.get(pid, NoneVoice())
