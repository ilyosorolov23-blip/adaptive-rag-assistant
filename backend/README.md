# Adaptive Multimodal Agentic RAG — Backend

Ingests PDFs/text into Qdrant, then answers questions through a LangGraph
agent that grades its own retrieval, falls back to web search when the
documents are weak, and checks its own answer for hallucination before
replying.

```
question -> retrieve -> grade_documents --(weak/none)--> web_search -> generate
                             |--(relevant)-------------------------------^
                                                                          |
                    generate --(not grounded)--> generate (retry)        |
                             --(not useful)-----> web_search -------------
                             --(useful)---------> done
```

A retry cap (`MAX_GENERATION_RETRIES`, `MAX_WEB_SEARCH_RETRIES`) guarantees
the graph always terminates.

## 1. Setup

```bash
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt

cp .env.example .env
# edit .env: set OPENAI_API_KEY (required) and TAVILY_API_KEY (for web fallback)
```

Leave `QDRANT_URL` blank in `.env` and Qdrant runs embedded — an on-disk
local instance, no server to stand up. Set it to a hosted URL (e.g. Qdrant
Cloud) to use a remote instance instead; no code changes needed.

## 2. Run

```bash
uvicorn app.main:app --reload --port 8000
```

Docs at `http://localhost:8000/docs`.

## 3. Ingest documents

```bash
curl -X POST http://localhost:8000/ingest \
  -F "files=@/path/to/your.pdf"
```

Images inside the PDF are captioned by a vision model (`OPENAI_VISION_MODEL`,
default `gpt-4o-mini`) so diagrams/screenshots become searchable text
alongside the regular chunks. Response:

```json
{"files": 1, "raw_documents": 12, "chunks_stored": 34, "images_captioned": 3}
```

## 4. Ask questions

```bash
curl -X POST http://localhost:8000/chat \
  -H "Content-Type: application/json" \
  -d '{"question": "What does the diagram on page 2 show?"}'
```

Response:

```json
{
  "answer": "...",
  "steps": ["retrieve", "grade_documents", "generate"],
  "sources": [{"content": "...", "source": "your.pdf", "page": 2, "origin": "document"}],
  "used_web_search": false
}
```

`steps` is the ordered trace of nodes the graph actually visited for this
question — render each as a pill in the frontend so the user can see the
agent's live decisions (e.g. `retrieve → grade_documents → web_search →
generate`).

## Project layout

```
app/
  config.py       Settings from env / .env
  vectorstore.py  Qdrant client + OpenAI embeddings (embedded or remote)
  ingest.py       PDF/text loading, image captioning, chunking, storage
  state.py        Shared GraphState TypedDict
  graders.py      Structured yes/no LLM graders (doc relevance, hallucination, usefulness)
  nodes.py        The 4 graph nodes + the 2 conditional-edge routers
  graph.py        Wires nodes + routers into the compiled LangGraph app
  main.py         FastAPI: /ingest, /chat, /health
```

## Notes / gotchas

- **Embedding dimension must match the collection.** `text-embedding-3-small`
  = 1536 dims (the default here). If you switch embedding models, delete
  the Qdrant collection (or point `QDRANT_COLLECTION` at a new name) —
  otherwise inserts will fail with a dimension mismatch.
- **Web fallback needs `TAVILY_API_KEY`.** Without it, `web_search` will
  raise on the first weak-retrieval question. Get a free key at
  https://tavily.com.
- **CORS is wide open (`*`)** for easy local frontend dev. Tighten
  `allow_origins` in `app/main.py` before deploying publicly.
- **Deployment target (per the guide):** Docker on Hugging Face Spaces
  (port 7860) works as-is — add a `Dockerfile` that `pip install`s
  `requirements.txt` and runs `uvicorn app.main:app --host 0.0.0.0 --port 7860`,
  and set your `.env` values as Space secrets.

## Evaluation hooks

The `steps`, `sources`, and `used_web_search` fields returned by `/chat` are
enough to compute the guide's metrics directly from logged responses:

- **Retrieval hit rate** — was a relevant chunk present in `sources` before
  any web fallback.
- **Groundedness / answer relevance** — already gated in-loop by
  `grade_hallucination` / `grade_answer_useful` in `app/graders.py`; log
  their scores to get a % across a test set.
- **Refusal correctness** — check whether `answer` says "I don't know" when
  `sources` is empty or web-only.
