from __future__ import annotations

from typing import Any

import pandas as pd

from core.config import Settings
from core.utils import write_json


def run_data_quality_checks(df: pd.DataFrame, settings: Settings, report_name: str) -> dict[str, Any]:
    """TODO(student): tao bo data quality checks.

    Pseudo-code:
    1. Check row count.
    2. Check `paper_id` not null va unique.
    3. Check `title` not null.
    4. Check do dai `summary`.
    5. Check freshness bang `age_days`.
    6. Ghi ket qua vao `data/quality/`.
    """
    summary_min_chars = 80
    checks = [
        {
            "name": "row_count_positive",
            "passed": len(df) > 0,
            "details": {"row_count": int(len(df))},
        },
        {
            "name": "paper_id_not_null",
            "passed": bool(
                "paper_id" in df
                and df["paper_id"].notna().all()
                and df["paper_id"].astype(str).str.strip().ne("").all()
            ),
            "details": {"null_paper_ids": int(df["paper_id"].isna().sum()) if "paper_id" in df else int(len(df))},
        },
        {
            "name": "paper_id_unique",
            "passed": bool(df["paper_id"].is_unique) if "paper_id" in df else False,
            "details": {
                "duplicate_paper_ids": int(df["paper_id"].duplicated().sum()) if "paper_id" in df else int(len(df))
            },
        },
        {
            "name": "title_not_null",
            "passed": bool(
                "title" in df and df["title"].notna().all() and df["title"].astype(str).str.strip().ne("").all()
            ),
            "details": {"null_titles": int(df["title"].isna().sum()) if "title" in df else int(len(df))},
        },
        {
            "name": "summary_length",
            "passed": bool((df["summary_chars"] >= summary_min_chars).all()) if "summary_chars" in df else False,
            "details": {
                "min_summary_chars": summary_min_chars,
                "too_short_rows": int((df["summary_chars"] < summary_min_chars).sum()) if "summary_chars" in df else int(len(df)),
            },
        },
        {
            "name": "freshness_threshold",
            "passed": bool((df["age_days"] <= settings.freshness_threshold_days).all()) if "age_days" in df else False,
            "details": {
                "threshold_days": settings.freshness_threshold_days,
                "stale_rows": int((df["age_days"] > settings.freshness_threshold_days).sum()) if "age_days" in df else int(len(df)),
            },
        },
    ]

    payload = {
        "report_name": report_name,
        "total_rows": int(len(df)),
        "all_passed": all(check["passed"] for check in checks),
        "checks": checks,
    }
    write_json(settings.paths.quality_dir / f"{report_name}.json", payload)
    return payload


def build_freshness_report(df: pd.DataFrame, settings: Settings, report_path) -> dict[str, Any]:
    """TODO(student): tong hop freshness report.

    Pseudo-code:
    1. Tim latest va oldest published date.
    2. Dem so dong stale.
    3. Tao payload:
       - latest_published
       - oldest_published
       - stale_rows
       - total_rows
       - is_fresh
    4. Ghi JSON report.
    """
    if df.empty:
        payload = {
            "latest_published": None,
            "oldest_published": None,
            "stale_rows": 0,
            "total_rows": 0,
            "freshness_threshold_days": settings.freshness_threshold_days,
            "is_fresh": False,
        }
        write_json(report_path, payload)
        return payload

    published_ts = pd.to_datetime(df["published"], errors="coerce", utc=True)
    stale_rows = int((df["age_days"] > settings.freshness_threshold_days).sum()) if "age_days" in df else int(len(df))
    latest = published_ts.max()
    oldest = published_ts.min()
    payload = {
        "latest_published": latest.date().isoformat() if pd.notna(latest) else None,
        "oldest_published": oldest.date().isoformat() if pd.notna(oldest) else None,
        "stale_rows": stale_rows,
        "total_rows": int(len(df)),
        "freshness_threshold_days": settings.freshness_threshold_days,
        "is_fresh": stale_rows == 0,
    }
    write_json(report_path, payload)
    return payload
