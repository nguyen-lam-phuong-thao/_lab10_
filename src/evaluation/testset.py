from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any

import pandas as pd

from core.utils import normalize_whitespace, write_json


MIN_DOCUMENTS = 3
MAX_DOCUMENTS = 6
TEST_SET_SCHEMA_VERSION = "v2"


def _clean_text(value: Any) -> str:
    if value is None:
        return ""
    return normalize_whitespace(str(value))


def _build_summary_answer(summary: str) -> str:
    normalized = _clean_text(summary)
    if len(normalized) <= 320:
        return normalized
    return normalized[:317].rstrip() + "..."


def _build_question_clue(row: pd.Series) -> str:
    summary = _clean_text(row.get("summary"))
    primary_category = _clean_text(row.get("primary_category"))
    categories = _clean_text(row.get("categories_joined"))
    snippet_words = summary.split()[:18]
    snippet = " ".join(snippet_words)
    if len(summary.split()) > len(snippet_words):
        snippet += " ..."

    parts: list[str] = []
    if primary_category:
        parts.append(f"document type {primary_category}")
    elif categories:
        parts.append(f"categories {categories}")
    if snippet:
        parts.append(f"abstract snippet: {snippet}")
    return "; ".join(parts)


def _make_sample(
    sample_id: str,
    question_type: str,
    question: str,
    ground_truth: str,
    paper_id: str,
) -> dict[str, Any]:
    return {
        "id": sample_id,
        "question_type": question_type,
        "question": question,
        "ground_truth": ground_truth,
        "ground_truth_doc_ids": [paper_id],
    }


def compute_test_set_metadata(samples: list[dict[str, Any]], output_path: Path | None = None) -> dict[str, Any]:
    canonical = json.dumps(samples, ensure_ascii=True, sort_keys=True, separators=(",", ":"))
    return {
        "test_set_size": len(samples),
        "test_set_path": str(output_path) if output_path else "",
        "schema_version": TEST_SET_SCHEMA_VERSION,
        "test_set_signature": hashlib.sha256(canonical.encode("utf-8")).hexdigest(),
    }


def build_test_set(df: pd.DataFrame, output_path: Path | None = None) -> list[dict[str, Any]]:
    """TODO(student): tao bo evaluation set tu cleaned dataframe.

    Pseudo-code:
    1. Kiem tra so luong document toi thieu.
    2. Chon mot so paper dai dien.
    3. Tao nhieu loai cau hoi:
       - summary
       - authors
       - date
       - categories
    4. Moi row can co:
       - id
       - question_type
       - question
       - ground_truth
       - ground_truth_doc_ids
    5. Ghi file JSON vao output_path.
    """
    if len(df) < MIN_DOCUMENTS:
        raise ValueError(f"Need at least {MIN_DOCUMENTS} cleaned documents to build a test set, got {len(df)}.")

    working = df.copy()
    if "published" in working.columns:
        working = working.sort_values(by=["published", "paper_id"], ascending=[False, True], kind="stable")
    else:
        working = working.sort_values(by=["paper_id"], ascending=[True], kind="stable")
    working = working.drop_duplicates(subset=["paper_id"], keep="first").head(MAX_DOCUMENTS).reset_index(drop=True)

    samples: list[dict[str, Any]] = []
    for index, row in working.iterrows():
        paper_id = _clean_text(row.get("paper_id"))
        summary = _clean_text(row.get("summary"))
        authors = _clean_text(row.get("authors_joined"))
        published = _clean_text(row.get("published"))
        categories = _clean_text(row.get("categories_joined"))
        clue = _build_question_clue(row)

        if not paper_id or not clue or not summary:
            continue

        sample_prefix = f"paper-{index + 1}"
        samples.append(
            _make_sample(
                sample_id=f"{sample_prefix}-summary",
                question_type="summary",
                question=f"What is the paper with {clue} mainly about?",
                ground_truth=_build_summary_answer(summary),
                paper_id=paper_id,
            )
        )

        if authors:
            samples.append(
                _make_sample(
                    sample_id=f"{sample_prefix}-authors",
                    question_type="authors",
                    question=f"Who authored the paper with {clue}?",
                    ground_truth=authors,
                    paper_id=paper_id,
                )
            )

        if published:
            samples.append(
                _make_sample(
                    sample_id=f"{sample_prefix}-date",
                    question_type="date",
                    question=f"When was the paper with {clue} published?",
                    ground_truth=published,
                    paper_id=paper_id,
                )
            )

        if categories:
            samples.append(
                _make_sample(
                    sample_id=f"{sample_prefix}-categories",
                    question_type="categories",
                    question=f"What categories are associated with the paper with {clue}?",
                    ground_truth=categories,
                    paper_id=paper_id,
                )
            )

    if not samples:
        raise ValueError("No valid evaluation samples could be created from the cleaned dataframe.")

    if output_path is not None:
        write_json(output_path, samples)
    return samples
