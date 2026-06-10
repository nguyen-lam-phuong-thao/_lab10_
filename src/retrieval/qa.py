from __future__ import annotations

from dataclasses import dataclass

from core.config import Settings
from core.utils import normalize_whitespace
from retrieval.index import LocalEmbeddingIndex, SearchResult
from retrieval.llm import build_llm


@dataclass(frozen=True)
class AnswerResult:
    question: str
    answer: str
    retrieved_doc_ids: list[str]
    retrieved_contexts: list[str]
    retrieved_titles: list[str]


def _build_context(results: list[SearchResult]) -> str:
    blocks: list[str] = []
    for index, result in enumerate(results, start=1):
        metadata = result.metadata
        blocks.append(
            "\n".join(
                [
                    f"[Document {index}]",
                    f"paper_id: {result.paper_id}",
                    f"title: {result.title}",
                    f"published: {metadata.get('published', '')}",
                    f"authors: {metadata.get('authors_joined', '')}",
                    f"categories: {metadata.get('categories_joined', '')}",
                    f"summary: {metadata.get('summary', '')}",
                ]
            )
        )
    return "\n\n".join(blocks)


def _extract_text_content(response) -> str:
    content = getattr(response, "content", response)
    if isinstance(content, list):
        text_parts: list[str] = []
        for item in content:
            if isinstance(item, dict):
                text_parts.append(str(item.get("text", "")))
            else:
                text_parts.append(str(item))
        return normalize_whitespace(" ".join(part for part in text_parts if part))
    return normalize_whitespace(str(content))


def _answer_from_context(question: str, settings: Settings, retrieved: list[SearchResult]) -> str:
    prompt = f"""
Answer the question using only the retrieved paper contexts.

Rules:
- Use only supported facts from the contexts.
- If the answer is not supported, reply exactly: I don't know from the indexed corpus.
- Keep the answer concise.

Question: {question}

Retrieved contexts:
{_build_context(retrieved)}
""".strip()
    llm = build_llm(settings=settings, temperature=0.0)
    return _extract_text_content(llm.invoke(prompt))


def answer_question(question: str, settings: Settings, index: LocalEmbeddingIndex, top_k: int | None = None) -> AnswerResult:
    retrieved = index.search(question, top_k=top_k)
    if not retrieved:
        answer = "I don't know from the indexed corpus."
    else:
        answer = _answer_from_context(question, settings, retrieved)
    return AnswerResult(
        question=question,
        answer=answer,
        retrieved_doc_ids=[item.paper_id for item in retrieved],
        retrieved_contexts=[item.content for item in retrieved],
        retrieved_titles=[item.title for item in retrieved],
    )
