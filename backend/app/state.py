"""
Shared state passed between every node in the LangGraph agent.
"""
from typing import TypedDict


class Source(TypedDict, total=False):
    content: str
    source: str
    page: int | None
    origin: str  # "document" or "web"


class GraphState(TypedDict, total=False):
    question: str
    documents: list[dict]        # working set of retrieved/kept chunks
    generation: str               # current draft answer
    sources: list[Source]         # sources actually used, for citation display
    steps: list[str]              # ordered trace of nodes visited, for the UI
    generation_retries: int
    web_search_retries: int
    used_web_search: bool
