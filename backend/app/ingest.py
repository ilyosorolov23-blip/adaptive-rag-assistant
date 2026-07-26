"""
Ingestion pipeline: Load -> Chunk (+ caption images) -> Embed -> Store.

Supports .pdf and .txt/.md files. Images embedded in PDFs are captioned by
a vision model (gpt-4o-mini) so diagrams/screenshots become searchable text
alongside the regular chunks -- this is the "multimodal" part of the guide.
"""
import base64
import io
from pathlib import Path

import fitz  # PyMuPDF
from langchain_core.documents import Document
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_openai import ChatOpenAI

from app.config import settings
from app.vectorstore import get_vectorstore

_vision_llm = None


def _get_vision_llm() -> ChatOpenAI:
    global _vision_llm
    if _vision_llm is None:
        _vision_llm = ChatOpenAI(
            model=settings.VISION_MODEL,
            api_key=settings.OPENAI_API_KEY,
            temperature=0,
        )
    return _vision_llm


def caption_image(png_bytes: bytes) -> str:
    """Ask a vision model to describe an image so it becomes searchable text."""
    b64 = base64.b64encode(png_bytes).decode("utf-8")
    llm = _get_vision_llm()
    response = llm.invoke(
        [
            {
                "role": "user",
                "content": [
                    {
                        "type": "text",
                        "text": (
                            "Describe this image/diagram in 2-4 sentences, focused on "
                            "any facts, labels, numbers, or relationships a reader might "
                            "later search for. Be concrete and literal, not artistic."
                        ),
                    },
                    {
                        "type": "image_url",
                        "image_url": {"url": f"data:image/png;base64,{b64}"},
                    },
                ],
            }
        ]
    )
    return response.content.strip()


def load_pdf(path: str) -> list[Document]:
    """Extract text per page AND caption every embedded image."""
    docs: list[Document] = []
    pdf = fitz.open(path)
    filename = Path(path).name

    for page_index in range(len(pdf)):
        page = pdf[page_index]
        page_num = page_index + 1

        text = page.get_text().strip()
        if text:
            docs.append(
                Document(
                    page_content=text,
                    metadata={"source": filename, "page": page_num, "type": "text"},
                )
            )

        for img_index, img in enumerate(page.get_images(full=True)):
            xref = img[0]
            try:
                base_image = pdf.extract_image(xref)
                png_bytes = base_image["image"]
                caption = caption_image(png_bytes)
            except Exception as exc:  # noqa: BLE001 - keep ingest resilient
                caption = f"[Image could not be captioned: {exc}]"

            docs.append(
                Document(
                    page_content=f"[Image] {caption}",
                    metadata={
                        "source": filename,
                        "page": page_num,
                        "type": "image",
                        "image_index": img_index,
                    },
                )
            )

    pdf.close()
    return docs


def load_text(path: str) -> list[Document]:
    text = Path(path).read_text(encoding="utf-8", errors="ignore")
    return [Document(page_content=text, metadata={"source": Path(path).name, "type": "text"})]


def load_file(path: str) -> list[Document]:
    suffix = Path(path).suffix.lower()
    if suffix == ".pdf":
        return load_pdf(path)
    if suffix in (".txt", ".md"):
        return load_text(path)
    raise ValueError(f"Unsupported file type: {suffix}")


def chunk_documents(docs: list[Document]) -> list[Document]:
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=settings.CHUNK_SIZE,
        chunk_overlap=settings.CHUNK_OVERLAP,
    )
    return splitter.split_documents(docs)


def ingest_files(paths: list[str]) -> dict:
    """Full pipeline for a batch of files. Returns a small summary dict."""
    all_docs: list[Document] = []
    for path in paths:
        all_docs.extend(load_file(path))

    chunks = chunk_documents(all_docs)
    if not chunks:
        return {"files": len(paths), "raw_documents": 0, "chunks_stored": 0}

    get_vectorstore().add_documents(chunks)

    return {
        "files": len(paths),
        "raw_documents": len(all_docs),
        "chunks_stored": len(chunks),
        "images_captioned": sum(1 for d in all_docs if d.metadata.get("type") == "image"),
    }
