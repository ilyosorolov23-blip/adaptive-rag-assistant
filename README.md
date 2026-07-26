# Adaptive Multimodal Agentic RAG Assistant

A document assistant that doesn't just retrieve and answer — it decides.
It grades its own evidence, falls back to web search when the documents
are weak, and checks its answer for hallucination before replying.

Stack: **LangGraph · LangChain · Qdrant · FastAPI · Next.js**

```
backend/    LangGraph agent, ingestion, FastAPI (/ingest, /chat, /health)
frontend/   Next.js chat console — renders the agent's live decision trace
assets/     Architecture diagrams (decision graph, ingest pipeline)
```

## Visual 1 — The agentic decision graph

![Agentic decision graph](assets/agentic-decision-graph.svg)

## Visual 2 — The ingest pipeline

![Ingest pipeline](assets/ingest-pipeline.svg)

## Quickstart (local)

```bash
# 1. Backend
cd backend
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env   # add OPENAI_API_KEY, TAVILY_API_KEY
uvicorn app.main:app --reload --port 8000

# 2. Frontend (new terminal)
cd frontend
npm install
cp .env.example .env.local
npm run dev
```

Open `http://localhost:3000`, click **+ ingest documents**, upload a PDF,
then ask a question. Full details in `backend/README.md` and
`frontend/README.md`.

## Deploy (free tier, per the guide)

**Backend → Hugging Face Spaces (Docker)**
1. Create a new Space, SDK = Docker.
2. Push `backend/` as the Space repo root (it already has a `Dockerfile`
   listening on port 7860, and `README_HF_SPACE.md` with the required
   Space metadata header — rename it to `README.md` in the Space repo).
3. Add `OPENAI_API_KEY` and `TAVILY_API_KEY` as **Repository secrets**.
4. Confirm `https://<space>.hf.space/health` returns `{"status":"ok"}`.

**Frontend → Vercel**
1. Import the repo, set **Root Directory** = `frontend`.
2. Set env var `NEXT_PUBLIC_API_URL` = your Space URL.
3. Deploy.

## Evaluation — prove it works

Every `/chat` response returns `steps`, `sources`, and `used_web_search`,
which is enough to compute the guide's metrics directly from logged runs:

| Metric | How to measure |
|---|---|
| Retrieval hit rate | % of questions where a relevant chunk is in `sources` before any web fallback (`used_web_search: false` and non-empty `sources`) |
| Groundedness | Already gated in-loop by `grade_hallucination` (`app/graders.py`) — log its score across a test set |
| Answer relevance | Already gated in-loop by `grade_answer_useful` — log its score |
| Refusal correctness | Does `answer` say "I don't know" when `sources` is empty or web-only |
| Latency / cost | Time `/chat` calls; sum tokens per query from your OpenAI usage dashboard |

Suggested experiments (per the guide): chunk size 500 vs 1000 vs 2000
(`CHUNK_SIZE` in `.env`), top-K 2 vs 4 vs 8 (`RETRIEVER_TOP_K`), agent
with/without `grade_documents`, agent with/without `web_search` — run each
against a fixed question set and diff the metrics table above.

### Error analysis template

For each of 3 wrong answers, trace which node failed and log one fix:

| # | Question | `steps` trace | Failure point | Fix |
|---|---|---|---|---|
| 1 | | | bad retrieval / grading dropped a good chunk / generation ignored context / web fallback added noise | |
| 2 | | | | |
| 3 | | | | |

## Submission checklist

- [x] Repo with `backend/` (agent + API) and `frontend/`
- [x] LangGraph agent with retrieve → grade → web fallback → generate → self-check, retry-capped
- [x] Multimodal ingest (image captioning via vision model)
- [x] `/health`, `/ingest`, `/chat` implemented and smoke-tested
- [x] Frontend renders live agent steps + citations
- [x] Deployment configs: `backend/Dockerfile` (HF Spaces), Vercel-ready frontend
- [x] Required visuals: decision graph, ingest pipeline (above)
- [ ] Backend actually deployed (public `/health` URL) — needs your API keys
- [ ] Frontend actually deployed — needs the backend URL above
- [ ] Evaluation: metrics table + experiments run against real documents
- [ ] Error analysis: 3 real failing questions traced and fixed
- [ ] Screenshot of the frontend showing steps + citations (grab one once deployed)

The remaining boxes need your OpenAI/Tavily keys and a real document set —
they can't be completed with synthetic data without misrepresenting the
results.
