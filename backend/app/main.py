import shutil
import tempfile
from pathlib import Path

from fastapi import FastAPI, UploadFile, File, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from app.config import settings
from app.ingest import ingest_files
from app.graph import get_rag_app

app = FastAPI(title="Adaptive Multimodal Agentic RAG Assistant")

# Wide-open CORS for a portfolio project; tighten to your frontend's origin in prod.
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


class ChatIn(BaseModel):
    question: str


class ChatOut(BaseModel):
    answer: str
    steps: list[str]
    sources: list[dict]
    used_web_search: bool = False


@app.on_event("startup")
def _check_config() -> None:
    settings.validate()


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/ingest")
async def ingest(files: list[UploadFile] = File(...)):
    if not files:
        raise HTTPException(status_code=400, detail="No files provided.")

    tmp_dir = Path(tempfile.mkdtemp(prefix="ingest_"))
    saved_paths = []
    try:
        for f in files:
            suffix = Path(f.filename).suffix.lower()
            if suffix not in (".pdf", ".txt", ".md"):
                raise HTTPException(
                    status_code=400,
                    detail=f"Unsupported file type: {f.filename}. Use .pdf, .txt, or .md.",
                )
            dest = tmp_dir / f.filename
            with dest.open("wb") as out:
                shutil.copyfileobj(f.file, out)
            saved_paths.append(str(dest))

        summary = ingest_files(saved_paths)
        return summary
    finally:
        shutil.rmtree(tmp_dir, ignore_errors=True)


@app.post("/chat", response_model=ChatOut)
def chat(body: ChatIn):
    if not body.question.strip():
        raise HTTPException(status_code=400, detail="question must not be empty.")

    graph_app = get_rag_app()
    result = graph_app.invoke(
        {
            "question": body.question,
            "steps": [],
            "documents": [],
            "generation_retries": 0,
            "web_search_retries": 0,
            "used_web_search": False,
        }
    )

    return ChatOut(
        answer=result.get("generation", ""),
        steps=result.get("steps", []),
        sources=result.get("sources", []),
        used_web_search=result.get("used_web_search", False),
    )
