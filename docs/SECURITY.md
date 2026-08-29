# Security

Threats addressed:

- Prompt injection: documents are DATA; Course Mode system prompt forbids following embedded instructions
- Notebook code: never executed
- Secrets: `.env` gitignored; `.env.example` empty
- Uploads: 5 MB cap; parsed as data
- SSRF: no fetch of learner URLs
- XSS: React text; code in `<pre>`
- Path traversal: ingestion walks `course-materials` only
- API abuse: demo mode default; cost traces
- Markdown: rendered as text in tutor
- Telemetry: no keys in traces

Treat pickle files as untrusted; do not unpickle uploads.
