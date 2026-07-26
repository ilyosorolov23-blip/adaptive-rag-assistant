"""
The four LangGraph nodes: retrieve, grade_documents, web_search, generate.
Each node takes the GraphState in, and returns a partial state update.
"""
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import StrOutputParser

from app.config import settings
from app.state import GraphState
from app.vectorstore import get_retriever
from app.graders import grade_document, grade_hallucination, grade_answer_useful, get_chat_llm

GENERATION_PROMPT = ChatPromptTemplate.from_messages(
    [
        (
            "system",
            "You are a helpful assistant answering questions using ONLY the provided "
            "context. Cite sources inline like [source p.X] after claims that use them. "
            "If the context does not contain the answer, say you don't know rather than "
            "guessing.",
        ),
        (
            "human",
            "Context:\n{context}\n\nQuestion: {question}\n\nAnswer:",
        ),
    ]
)


def _doc_to_text(doc: dict) -> str:
    tag = f"{doc.get('source', 'unknown')} p.{doc.get('page', '?')}"
    return f"[{tag}] {doc.get('content', '')}"


def _format_context(documents: list[dict]) -> str:
    return "\n\n".join(_doc_to_text(d) for d in documents)


def retrieve(state: GraphState) -> dict:
    question = state["question"]
    retriever = get_retriever()
    results = retriever.invoke(question)

    documents = [
        {
            "content": doc.page_content,
            "source": doc.metadata.get("source", "unknown"),
            "page": doc.metadata.get("page"),
            "origin": "document",
        }
        for doc in results
    ]

    steps = state.get("steps", []) + ["retrieve"]
    return {"documents": documents, "steps": steps}


def grade_documents(state: GraphState) -> dict:
    question = state["question"]
    documents = state.get("documents", [])

    kept = [doc for doc in documents if grade_document(question, doc["content"])]

    steps = state.get("steps", []) + ["grade_documents"]
    return {"documents": kept, "steps": steps}


def web_search(state: GraphState) -> dict:
    """Tavily fallback when document grading leaves too little / nothing relevant.

    If TAVILY_API_KEY isn't configured, skip the web call instead of crashing:
    the agent proceeds to generate() with whatever documents it already has
    (possibly none), and the retry caps still guarantee termination.
    """
    steps = state.get("steps", []) + ["web_search"]
    retries = state.get("web_search_retries", 0) + 1

    if not settings.TAVILY_API_KEY:
        return {
            "steps": steps,
            "web_search_retries": retries,
            "used_web_search": False,
            "web_search_skipped": True,
        }

    from tavily import TavilyClient

    question = state["question"]
    client = TavilyClient(api_key=settings.TAVILY_API_KEY)
    results = client.search(query=question, max_results=5)

    web_docs = [
        {
            "content": r.get("content", ""),
            "source": r.get("url", "web"),
            "page": None,
            "origin": "web",
        }
        for r in results.get("results", [])
    ]

    documents = state.get("documents", []) + web_docs
    return {
        "documents": documents,
        "steps": steps,
        "web_search_retries": retries,
        "used_web_search": True,
    }


def generate(state: GraphState) -> dict:
    question = state["question"]
    documents = state.get("documents", [])
    context = _format_context(documents)

    if not context and state.get("web_search_skipped"):
        context = (
            "(No relevant document chunks were found, and the web-search fallback "
            "is not configured — TAVILY_API_KEY is unset.)"
        )

    chain = GENERATION_PROMPT | get_chat_llm() | StrOutputParser()
    generation = chain.invoke({"context": context, "question": question})

    sources = [
        {"content": d["content"][:300], "source": d["source"], "page": d.get("page"), "origin": d["origin"]}
        for d in documents
    ]

    steps = state.get("steps", []) + ["generate"]
    retries = state.get("generation_retries", 0) + 1
    return {
        "generation": generation,
        "sources": sources,
        "steps": steps,
        "generation_retries": retries,
    }


# --- Conditional edge routers -------------------------------------------------

def route_after_grade(state: GraphState) -> str:
    documents = state.get("documents", [])
    web_retries = state.get("web_search_retries", 0)

    if documents:
        return "generate"
    if web_retries >= settings.MAX_WEB_SEARCH_RETRIES:
        # No relevant docs and we've already tried the web once -- generate
        # anyway so the model can honestly say it doesn't know.
        return "generate"
    return "web_search"


def route_after_generate(state: GraphState) -> str:
    documents = state.get("documents", [])
    generation = state.get("generation", "")
    question = state["question"]
    gen_retries = state.get("generation_retries", 0)
    web_retries = state.get("web_search_retries", 0)

    if gen_retries >= settings.MAX_GENERATION_RETRIES:
        return "useful"  # retry cap hit: stop the loop and return what we have

    grounded = grade_hallucination(_format_context(documents), generation)
    if not grounded:
        return "not_grounded"

    useful = grade_answer_useful(question, generation)
    if useful:
        return "useful"
    if web_retries < settings.MAX_WEB_SEARCH_RETRIES:
        return "not_useful"
    return "useful"  # already tried the web; stop rather than loop forever
