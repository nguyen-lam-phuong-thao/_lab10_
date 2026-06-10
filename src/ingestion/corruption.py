from __future__ import annotations

import pandas as pd

from core.utils import write_json


def _rebuild_text_for_embedding(row: pd.Series) -> str:
    parts = [
        f"Title: {row.get('title', '')}".strip(),
        f"Authors: {row.get('authors_joined', '')}".strip() if row.get("authors_joined", "") else "",
        f"Categories: {row.get('categories_joined', '')}".strip() if row.get("categories_joined", "") else "",
        f"Published: {row.get('published', '')}".strip() if row.get("published", "") else "",
        f"Summary: {row.get('summary', '')}".strip(),
    ]
    return "\n".join(part for part in parts if part and not part.endswith(":"))


def _recompute_fields(df: pd.DataFrame) -> pd.DataFrame:
    rebuilt = df.copy()
    published_ts = pd.to_datetime(rebuilt["published"], errors="coerce", utc=True)
    now = pd.Timestamp.utcnow().normalize()
    rebuilt["summary"] = rebuilt["summary"].fillna("").astype(str)
    rebuilt["title"] = rebuilt["title"].fillna("").astype(str)
    rebuilt["summary_chars"] = rebuilt["summary"].str.len()
    rebuilt["age_days"] = (now - published_ts.dt.normalize()).dt.days.fillna(9999).astype(int)
    rebuilt["text_for_embedding"] = rebuilt.apply(_rebuild_text_for_embedding, axis=1)
    return rebuilt


def corrupt_clean_dataframe(df: pd.DataFrame, output_log_path) -> pd.DataFrame:
    """TODO(student): simulate nhieu dang data corruption.

    Pseudo-code:
    1. Drop mot so latest records.
    2. Blank summary o mot so dong.
    3. Inject noise vao text.
    4. Lam title bi truncate.
    5. Lam published date cu di.
    6. Add duplicate rows.
    7. Rebuild `text_for_embedding`.
    8. Ghi corruption log vao output_log_path.
    """
    working = df.copy()
    if working.empty:
        write_json(output_log_path, {"steps": [], "input_rows": 0, "output_rows": 0})
        return working

    if "published" in working.columns:
        working = working.sort_values(by=["published", "paper_id"], ascending=[False, True], kind="stable").reset_index(drop=True)
    else:
        working = working.reset_index(drop=True)

    steps: list[dict] = []
    input_rows = int(len(working))

    drop_count = min(2, max(1, len(working) // 10))
    dropped_ids = working.head(drop_count)["paper_id"].tolist()
    working = working.iloc[drop_count:].reset_index(drop=True)
    steps.append({"action": "drop_latest_records", "count": drop_count, "paper_ids": dropped_ids})

    if not working.empty:
        blank_count = min(2, len(working))
        blank_indexes = list(range(blank_count))
        working.loc[blank_indexes, "summary"] = ""
        steps.append({"action": "blank_summary", "count": blank_count, "row_indexes": blank_indexes})

    if len(working) > 2:
        noise_indexes = list(range(2, min(4, len(working))))
        working.loc[noise_indexes, "summary"] = (
            working.loc[noise_indexes, "summary"].fillna("").astype(str)
            + " ### CORRUPTED_TEXT ### lorem ipsum !!!"
        )
        steps.append({"action": "add_noise_summary", "count": len(noise_indexes), "row_indexes": noise_indexes})

    if not working.empty:
        truncate_indexes = list(range(min(2, len(working))))
        for idx in truncate_indexes:
            title = str(working.at[idx, "title"])
            working.at[idx, "title"] = title[: max(12, len(title) // 3)].rstrip(" -:;,")
        steps.append({"action": "truncate_title", "count": len(truncate_indexes), "row_indexes": truncate_indexes})

    if len(working) > 2:
        stale_indexes = list(range(max(0, len(working) - 2), len(working)))
        working.loc[stale_indexes, "published"] = "2020-01-01"
        steps.append({"action": "stale_publication_date", "count": len(stale_indexes), "row_indexes": stale_indexes})

    duplicate_count = 0
    if not working.empty:
        duplicate_rows = working.head(min(2, len(working))).copy()
        working = pd.concat([working, duplicate_rows], ignore_index=True)
        duplicate_count = int(len(duplicate_rows))
        steps.append(
            {
                "action": "duplicate_rows",
                "count": duplicate_count,
                "paper_ids": duplicate_rows["paper_id"].tolist(),
            }
        )

    corrupted = _recompute_fields(working)
    write_json(
        output_log_path,
        {
            "input_rows": input_rows,
            "output_rows": int(len(corrupted)),
            "steps": steps,
        },
    )
    return corrupted
