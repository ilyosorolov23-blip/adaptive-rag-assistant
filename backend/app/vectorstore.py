"""
Qdrant vector store setup.

If QDRANT_URL is blank, Qdrant runs "embedded": an on-disk local instance,
no server to stand up. Set QDRANT_URL (e.g. a Qdrant Cloud URL) to point at
a hosted instance instead -- no code changes needed, just env vars.
"""
from functools import lru_cache

from qdrant_client import QdrantClient
from qdrant_client.http.models import Distance, VectorParams
from langchain_openai import OpenAIEmbeddings
from langchain_qdrant import QdrantVectorStore

from app.config import settings


@lru_cache(maxsize=1)
def get_embeddings() -> OpenAIEmbeddings:
    return OpenAIEmbeddings(
        model=settings.EMBEDDING_MODEL,
        api_key=settings.OPENAI_API_KEY,
    )


@lru_cache(maxsize=1)
def get_qdrant_client() -> QdrantClient:
    if settings.QDRANT_URL:
        return QdrantClient(url=settings.QDRANT_URL, api_key=settings.QDRANT_API_KEY or None)
    # Embedded / local on-disk mode -- no server required.
    return QdrantClient(path=settings.QDRANT_LOCAL_PATH)


def _ensure_collection(client: QdrantClient) -> None:
    collections = {c.name for c in client.get_collections().collections}
    if settings.QDRANT_COLLECTION not in collections:
        client.create_collection(
            collection_name=settings.QDRANT_COLLECTION,
            vectors_config=VectorParams(
                size=settings.EMBEDDING_DIM,
                distance=Distance.COSINE,
            ),
        )


@lru_cache(maxsize=1)
def get_vectorstore() -> QdrantVectorStore:
    client = get_qdrant_client()
    _ensure_collection(client)
    return QdrantVectorStore(
        client=client,
        collection_name=settings.QDRANT_COLLECTION,
        embedding=get_embeddings(),
    )


def get_retriever(k: int | None = None):
    k = k or settings.RETRIEVER_TOP_K
    return get_vectorstore().as_retriever(search_kwargs={"k": k})
