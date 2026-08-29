# Architecture

```mermaid
flowchart TB
  Browser --> Next
  Next -->|/api rewrite| FastAPI
  FastAPI --> SQLite
  FastAPI --> TwinEngine
  TwinEngine --> WS[WebSocket /twins/stream]
  WS --> OmniBridge
  FastAPI --> Providers
  Providers --> OpenAI
  Providers --> NIM
  Providers --> Demo
```

## Apps

| Path | Role |
|------|------|
| `apps/web` | Next.js 15 App Router, Tailwind |
| `services/api` | FastAPI domains: course, retrieval, tutor, mastery, questions, review, experiments, twins, providers, voice, research |
| `services/twin-engine` | Canonical TwinState |
| `services/omniverse-bridge` | WS fan-out |
| `course-materials` | NVIDIA DLI sources |
| `integrations/omniverse-twin` | Kit/USD scaffold only |
| `deploy/` | docker, modal, vercel, nvidia |

## Multi-course

`Course` rows and ingestion by extension keep a second technical course loadable. No billing/SSO in v1.

## Providers

Never import a vendor SDK on the required path. Demo retrieval is default. Failed OpenAI/NIM calls disclose fallback.
