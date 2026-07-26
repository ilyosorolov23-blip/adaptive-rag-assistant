"""
Assembles the decision graph:

    question -> retrieve -> grade_documents --(weak/none)--> web_search -> generate
                                 |--(relevant)-------------------------------^
                                                                              |
                        generate --(not grounded)--> generate (retry)        |
                                 --(not useful)-----> web_search -------------
                                 --(useful)---------> END

A retry cap (MAX_GENERATION_RETRIES, MAX_WEB_SEARCH_RETRIES in config) guarantees
the graph always terminates.
"""
from functools import lru_cache

from langgraph.graph import StateGraph, END

from app.state import GraphState
from app.nodes import (
    retrieve,
    grade_documents,
    web_search,
    generate,
    route_after_grade,
    route_after_generate,
)


def build_graph():
    g = StateGraph(GraphState)

    g.add_node("retrieve", retrieve)
    g.add_node("grade_documents", grade_documents)
    g.add_node("web_search", web_search)
    g.add_node("generate", generate)

    g.set_entry_point("retrieve")
    g.add_edge("retrieve", "grade_documents")

    g.add_conditional_edges(
        "grade_documents",
        route_after_grade,
        {"web_search": "web_search", "generate": "generate"},
    )
    g.add_edge("web_search", "generate")

    g.add_conditional_edges(
        "generate",
        route_after_generate,
        {"useful": END, "not_grounded": "generate", "not_useful": "web_search"},
    )

    return g.compile()


@lru_cache(maxsize=1)
def get_rag_app():
    return build_graph()
