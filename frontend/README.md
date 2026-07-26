# Adaptive RAG — Agent Console (frontend)

A chat UI whose signature element is the **trace rail**: a live strip of
connected nodes under each answer showing the actual path the LangGraph
agent took through the decision graph — `retrieve → grade docs → web
search → generate` — including loop-backs (↺) when the agent
self-corrects. Sources are grouped under a collapsible drawer, tagged
`doc` vs `web` so it's visible when the web fallback fired.

Design tokens: graphite background (`#0b0f16`), one accent color per node
type (blue = retrieve, amber = grade, violet = web search, green =
generate/useful, red = retry/not-grounded), IBM Plex Mono for
labels/eyebrows, IBM Plex Sans for body text.

## Run locally

```bash
npm install
cp .env.example .env.local   # set NEXT_PUBLIC_API_URL if backend isn't on :8000
npm run dev
```

Open `http://localhost:3000`. Make sure the backend (`../backend`) is
running first — start there with `/ingest` before asking questions.

## Deploy (Vercel, free tier)

1. Push this repo to GitHub.
2. In Vercel: **New Project** → import the repo → set **Root Directory**
   to `frontend`.
3. Add an environment variable: `NEXT_PUBLIC_API_URL` = your deployed
   backend URL (e.g. the Hugging Face Space URL).
4. Deploy. No `vercel.json` needed — Next.js is auto-detected.

## Files

```
app/
  layout.js     Font loading (IBM Plex Mono/Sans) + metadata
  page.js       Renders <Chat />
  globals.css   Design tokens (CSS variables) + base styles
components/
  Chat.js       Transcript, composer, ingest panel, fetch calls to /chat and /ingest
  TraceRail.js  The signature decision-path visualization
  Sources.js    Collapsible citations, grouped by doc/web origin
```
