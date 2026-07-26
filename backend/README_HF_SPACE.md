---
title: Adaptive Agentic RAG Backend
emoji: 🧭
colorFrom: blue
colorTo: green
sdk: docker
app_port: 7860
pinned: false
---

# Adaptive Multimodal Agentic RAG — Backend API

FastAPI + LangGraph agent. See the main repo README for full docs.

- `GET /health` — liveness check
- `POST /ingest` — multipart file upload (`.pdf`, `.txt`, `.md`)
- `POST /chat` — `{"question": "..."}` → agent answer + decision trace + sources

## Required Space secrets

Set these under **Settings → Repository secrets**:

- `OPENAI_API_KEY` (required)
- `TAVILY_API_KEY` (required for the web-search fallback)

Optional: `OPENAI_CHAT_MODEL`, `OPENAI_VISION_MODEL`, `OPENAI_EMBEDDING_MODEL`,
`QDRANT_URL` / `QDRANT_API_KEY` if pointing at a hosted Qdrant instead of the
embedded on-disk default.
