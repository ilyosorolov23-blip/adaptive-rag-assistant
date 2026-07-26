"""
LLM graders. Each one uses `.with_structured_output(...)` so a decision comes
back as a reliable yes/no field instead of free text that needs parsing.
"""
from functools import lru_cache

from langchain_openai import ChatOpenAI
from pydantic import BaseModel, Field

from app.config import settings


class YesNo(BaseModel):
    binary_score: str = Field(description='Answer strictly "yes" or "no".')
    reason: str = Field(description="One short sentence explaining the score.")


@lru_cache(maxsize=1)
def get_chat_llm() -> ChatOpenAI:
    return ChatOpenAI(model=settings.CHAT_MODEL, api_key=settings.OPENAI_API_KEY, temperature=0)


@lru_cache(maxsize=1)
def get_grader_llm():
    return get_chat_llm().with_structured_output(YesNo)


DOC_GRADE_PROMPT = """You are grading whether a retrieved document chunk is relevant \
to a user question.

Question: {question}

Document chunk:
{document}

If the chunk contains keywords or semantic meaning related to the question, grade it \
"yes". Otherwise "no". This is a lenient relevance filter to remove clearly unrelated \
chunks, not a strict correctness check."""

HALLUCINATION_GRADE_PROMPT = """You are grading whether an answer is grounded in / \
supported by a set of retrieved facts.

Retrieved facts:
{documents}

Answer:
{generation}

Give "yes" if the answer is supported by the facts (no invented claims), else "no"."""

ANSWER_USEFUL_PROMPT = """You are grading whether an answer actually resolves a \
user question.

Question: {question}

Answer:
{generation}

Give "yes" if the answer addresses and resolves the question, else "no"."""


def grade_document(question: str, document_text: str) -> bool:
    result = get_grader_llm().invoke(
        DOC_GRADE_PROMPT.format(question=question, document=document_text)
    )
    return result.binary_score.strip().lower() == "yes"


def grade_hallucination(documents_text: str, generation: str) -> bool:
    result = get_grader_llm().invoke(
        HALLUCINATION_GRADE_PROMPT.format(documents=documents_text, generation=generation)
    )
    return result.binary_score.strip().lower() == "yes"


def grade_answer_useful(question: str, generation: str) -> bool:
    result = get_grader_llm().invoke(
        ANSWER_USEFUL_PROMPT.format(question=question, generation=generation)
    )
    return result.binary_score.strip().lower() == "yes"
