from __future__ import annotations

from dataclasses import dataclass
from html import unescape
import re
from pathlib import Path

import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

from core.config import Settings
from core.utils import normalize_whitespace, read_json, write_json


CROSSREF_API_URL = "https://api.crossref.org/works"
CROSSREF_SELECT_FIELDS = [
    "DOI",
    "title",
    "abstract",
    "author",
    "published",
    "published-online",
    "published-print",
    "issued",
    "URL",
    "subject",
    "type",
    "indexed",
    "resource",
    "container-title",
    "link",
]
CROSSREF_MAILTO = "student-lab@example.com"
CROSSREF_USER_AGENT = f"day10-data-observability-lab/0.1 (mailto:{CROSSREF_MAILTO})"


@dataclass(frozen=True)
class PaperRecord:
    paper_id: str
    title: str
    summary: str
    authors: list[str]
    categories: list[str]
    primary_category: str
    published: str
    updated: str
    abs_url: str
    pdf_url: str
    comment: str


def _clean_text(value: str | None) -> str:
    if not value:
        return ""
    text = re.sub(r"</?jats:[^>]+>", " ", value)
    text = re.sub(r"<[^>]+>", " ", text)
    return normalize_whitespace(unescape(text))


def _extract_authors(item: dict) -> list[str]:
    authors: list[str] = []
    for author in item.get("author", []):
        if not isinstance(author, dict):
            continue
        parts = [
            _clean_text(author.get("given", "")),
            _clean_text(author.get("family", "")),
        ]
        full_name = normalize_whitespace(" ".join(part for part in parts if part))
        if not full_name:
            full_name = _clean_text(author.get("name", ""))
        if full_name:
            authors.append(full_name)
    return authors


def _extract_date(item: dict, *field_names: str) -> str:
    for field_name in field_names:
        field = item.get(field_name)
        if not isinstance(field, dict):
            continue
        date_parts = field.get("date-parts", [])
        if not date_parts or not isinstance(date_parts[0], list):
            continue
        parts = [str(part) for part in date_parts[0] if part is not None]
        if parts:
            return "-".join(part.zfill(2) if index > 0 else part for index, part in enumerate(parts[:3]))
    return ""


def _extract_pdf_url(item: dict) -> str:
    resource = item.get("resource")
    if isinstance(resource, dict):
        primary = resource.get("primary")
        if isinstance(primary, dict):
            primary_url = _clean_text(primary.get("URL", ""))
            if primary_url:
                return primary_url

    for link in item.get("link", []):
        if not isinstance(link, dict):
            continue
        content_type = str(link.get("content-type", "")).lower()
        intent = str(link.get("content-version", "")).lower()
        if "pdf" in content_type or "pdf" in intent:
            candidate = _clean_text(link.get("URL", ""))
            if candidate:
                return candidate
    return ""


def _build_comment(item: dict) -> str:
    container_titles = [_clean_text(title) for title in item.get("container-title", []) if _clean_text(title)]
    record_type = _clean_text(item.get("type", ""))
    parts: list[str] = []
    if container_titles:
        parts.append(f"container={container_titles[0]}")
    if record_type:
        parts.append(f"type={record_type}")
    return " | ".join(parts)


def parse_crossref_payload(payload: dict) -> list[PaperRecord]:
    """TODO(student): parse Crossref payload thanh list PaperRecord.

    Pseudo-code:
    1. Duyet `payload["message"]["items"]`.
    2. Lay DOI, title, abstract, authors, subject, dates, URLs.
    3. Chuan hoa text va bo record khong hop le.
    4. Tra ve list `PaperRecord`.
    """
    items = payload.get("message", {}).get("items", [])
    if not isinstance(items, list):
        return []

    records: list[PaperRecord] = []
    for item in items:
        if not isinstance(item, dict):
            continue

        paper_id = _clean_text(item.get("DOI", ""))
        titles = item.get("title", [])
        title = _clean_text(titles[0] if titles else "")
        summary = _clean_text(item.get("abstract", ""))
        authors = _extract_authors(item)
        categories = [_clean_text(subject) for subject in item.get("subject", []) if _clean_text(subject)]
        primary_category = categories[0] if categories else _clean_text(item.get("type", ""))
        published = _extract_date(item, "published-online", "published-print", "published", "issued")
        updated = _extract_date(item, "indexed", "created", "deposited", "issued")
        abs_url = _clean_text(item.get("URL", ""))
        pdf_url = _extract_pdf_url(item)
        comment = _build_comment(item)

        if not paper_id or not title or not summary:
            continue

        records.append(
            PaperRecord(
                paper_id=paper_id,
                title=title,
                summary=summary,
                authors=authors,
                categories=categories,
                primary_category=primary_category,
                published=published,
                updated=updated,
                abs_url=abs_url,
                pdf_url=pdf_url,
                comment=comment,
            )
        )
    return records


def fetch_source_records(settings: Settings) -> list[PaperRecord]:
    """TODO(student): goi source API, luu raw response, parse thanh records.

    Pseudo-code:
    1. Tao params tu `settings.source_query`, `settings.source_filter`, `settings.max_results`.
    2. Goi API voi retry cho cac status code nhu 429/503.
    3. Luu raw response vao `settings.paths.raw_api_response`.
    4. Parse payload bang `parse_crossref_payload`.
    5. Luu records vao `settings.paths.raw_records_json`.
    """
    if (
        not settings.refresh_source
        and settings.paths.raw_records_json.exists()
        and settings.paths.raw_api_response.exists()
    ):
        return load_raw_records(settings.paths.raw_records_json)

    params = {
        "query": settings.source_query,
        "filter": settings.source_filter,
        "rows": settings.max_results,
        "select": ",".join(CROSSREF_SELECT_FIELDS),
        "mailto": CROSSREF_MAILTO,
    }
    headers = {"User-Agent": CROSSREF_USER_AGENT}

    retry = Retry(
        total=4,
        backoff_factor=1.0,
        status_forcelist=(429, 500, 502, 503, 504),
        allowed_methods=("GET",),
        raise_on_status=False,
    )
    session = requests.Session()
    session.mount("https://", HTTPAdapter(max_retries=retry))
    session.mount("http://", HTTPAdapter(max_retries=retry))

    response = session.get(CROSSREF_API_URL, params=params, headers=headers, timeout=30)
    response.raise_for_status()
    payload = response.json()
    write_json(settings.paths.raw_api_response, payload)

    records = parse_crossref_payload(payload)
    write_json(settings.paths.raw_records_json, [record.__dict__ for record in records])
    return records


def load_raw_records(path: Path) -> list[PaperRecord]:
    """TODO(student): doc JSON snapshot va map thanh `PaperRecord`."""
    payload = read_json(path)
    if not isinstance(payload, list):
        raise ValueError(f"Expected list payload in {path}, got {type(payload).__name__}.")
    return [PaperRecord(**record) for record in payload]
