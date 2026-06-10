from __future__ import annotations

from datetime import datetime

import pandas as pd

from core.config import Settings
from core.utils import compact_join, normalize_whitespace, write_csv, write_json
from ingestion.crossref import PaperRecord


MIN_SUMMARY_CHARS = 80


def _normalize_text(value: str) -> str:
    return normalize_whitespace(value or "")


def _normalize_list(values: list[str]) -> list[str]:
    normalized: list[str] = []
    seen: set[str] = set()
    for value in values:
        cleaned = _normalize_text(value)
        if not cleaned:
            continue
        lowered = cleaned.casefold()
        if lowered in seen:
            continue
        seen.add(lowered)
        normalized.append(cleaned)
    return normalized


def _normalize_date(value: str) -> str:
    if not value:
        return ""
    parsed = pd.to_datetime(value, errors="coerce", utc=True)
    if pd.isna(parsed):
        return ""
    return parsed.date().isoformat()


def _build_text_for_embedding(row: dict) -> str:
    parts = [
        f"Title: {row['title']}",
        f"Authors: {row['authors_joined']}" if row["authors_joined"] else "",
        f"Categories: {row['categories_joined']}" if row["categories_joined"] else "",
        f"Published: {row['published']}" if row["published"] else "",
        f"Summary: {row['summary']}",
    ]
    return "\n".join(part for part in parts if part)


def build_clean_dataframe(records: list[PaperRecord], run_date: datetime) -> pd.DataFrame:
    """TODO(student): clean raw records thanh dataframe san sang de embed.

    Pseudo-code:
    1. Normalize title, summary, authors, categories.
    2. Parse published/updated date.
    3. Tinh age_days.
    4. Tao cot helper:
       - authors_joined
       - categories_joined
       - summary_chars
       - text_for_embedding
    5. Drop duplicates va filter row xau.
    6. Sort dataframe va return.
    """
    run_ts = pd.Timestamp(run_date)
    if run_ts.tzinfo is None:
        run_ts = run_ts.tz_localize("UTC")
    else:
        run_ts = run_ts.tz_convert("UTC")

    rows: list[dict] = []
    for record in records:
        title = _normalize_text(record.title)
        summary = _normalize_text(record.summary)
        authors = _normalize_list(record.authors)
        categories = _normalize_list(record.categories)
        primary_category = _normalize_text(record.primary_category) or (categories[0] if categories else "")
        published = _normalize_date(record.published)
        updated = _normalize_date(record.updated) or published
        abs_url = _normalize_text(record.abs_url)
        pdf_url = _normalize_text(record.pdf_url)
        comment = _normalize_text(record.comment)

        if not record.paper_id or not title or not summary or not published:
            continue

        published_ts = pd.to_datetime(published, utc=True)
        age_days = max((run_ts.normalize() - published_ts.normalize()).days, 0)
        authors_joined = compact_join(authors)
        categories_joined = compact_join(categories)

        row = {
            "paper_id": record.paper_id.strip(),
            "title": title,
            "summary": summary,
            "authors": authors,
            "categories": categories,
            "primary_category": primary_category,
            "published": published,
            "updated": updated,
            "abs_url": abs_url,
            "pdf_url": pdf_url,
            "comment": comment,
            "authors_joined": authors_joined,
            "categories_joined": categories_joined,
            "summary_chars": len(summary),
            "age_days": int(age_days),
        }
        row["text_for_embedding"] = _build_text_for_embedding(row)
        rows.append(row)

    columns = [
        "paper_id",
        "title",
        "summary",
        "authors",
        "categories",
        "primary_category",
        "published",
        "updated",
        "abs_url",
        "pdf_url",
        "comment",
        "authors_joined",
        "categories_joined",
        "summary_chars",
        "age_days",
        "text_for_embedding",
    ]
    if not rows:
        return pd.DataFrame(columns=columns)

    df = pd.DataFrame(rows, columns=columns)
    df = df[df["summary_chars"] >= MIN_SUMMARY_CHARS].copy()
    df = df.drop_duplicates(subset=["paper_id"], keep="first")
    df = df.drop_duplicates(subset=["title"], keep="first")
    df = df.sort_values(by=["published", "title"], ascending=[False, True], kind="stable").reset_index(drop=True)
    return df


def save_clean_dataframe(df: pd.DataFrame, settings: Settings) -> None:
    write_csv(df, settings.paths.clean_csv)
    write_json(settings.paths.clean_json, df.to_dict(orient="records"))
