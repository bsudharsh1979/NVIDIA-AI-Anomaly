# Voice architecture

`VoiceProvider`: `none`, `ElevenLabsVoiceProvider`, `SarvamVoiceProvider`, `OpenAIRealtimeVoiceProvider`.

TTS endpoints optional. Interruption is client-side abort plus `POST /api/v1/voice/interrupt`. Transcripts persist as tutor messages if the client sends text.
