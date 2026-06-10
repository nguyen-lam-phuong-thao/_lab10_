from __future__ import annotations

from pathlib import Path

import pandas as pd

from core.config import load_settings
from core.utils import now_utc, read_json, write_json
from evaluation import build_test_set, compute_test_set_metadata, evaluate_pipeline
from ingestion import build_clean_dataframe, fetch_source_records, load_raw_records, save_clean_dataframe
from observability import build_freshness_report, generate_phase1_report, run_data_quality_checks
from retrieval import LocalEmbeddingIndex, build_agent, run_agent_question


def _load_or_fetch_records(settings):
    if settings.paths.raw_records_json.exists() and not settings.refresh_source:
        return load_raw_records(settings.paths.raw_records_json)
    return fetch_source_records(settings)


def _load_or_build_test_set(settings, df: pd.DataFrame) -> list[dict]:
    current_test_set = build_test_set(df, output_path=None)
    current_metadata = compute_test_set_metadata(current_test_set, output_path=settings.paths.eval_testset)

    if settings.refresh_test_set or not settings.paths.eval_testset.exists():
        write_json(settings.paths.eval_testset, current_test_set)
        return current_test_set

    existing_test_set = read_json(settings.paths.eval_testset)
    existing_metadata = compute_test_set_metadata(existing_test_set, output_path=settings.paths.eval_testset)
    if existing_metadata != current_metadata:
        write_json(settings.paths.eval_testset, current_test_set)
        return current_test_set
    return existing_test_set


def _demo_agent(settings, index: LocalEmbeddingIndex) -> list[dict[str, str]]:
    questions = [
        "What is the most recent paper in the corpus about?",
        "Who authored the paper 'Retrieval-Augmented Large Language Model Agents for Automated Scientific Literature Review Generation'?",
    ]
    agent = build_agent(settings=settings, index=index)
    answers: list[dict[str, str]] = []
    for question in questions:
        answers.append(
            {
                "question": question,
                "answer": run_agent_question(agent, question),
            }
        )
    return answers


def main() -> None:
    """TODO(student): xay dung baseline pipeline end-to-end.

    Pseudo-code:
    1. Load settings.
    2. Load hoac fetch raw records.
    3. Clean data.
    4. Save clean CSV/JSON.
    5. Build Chroma index.
    6. Tao hoac load evaluation set.
    7. Evaluate.
    8. Run quality checks va freshness report.
    9. Tao markdown report.
    10. Co the demo agent tren vai sample question.
    """
    settings = load_settings(Path.cwd())

    records = _load_or_fetch_records(settings)
    clean_df = build_clean_dataframe(records, now_utc())
    save_clean_dataframe(clean_df, settings)

    index = LocalEmbeddingIndex.build(df=clean_df, settings=settings)
    test_set = _load_or_build_test_set(settings, clean_df)
    demo_answers = _demo_agent(settings, index)
    write_json(settings.paths.demo_answers, demo_answers)

    evaluation = evaluate_pipeline(
        settings=settings,
        index=index,
        test_set_path=settings.paths.eval_testset,
        metrics_output_path=settings.paths.baseline_metrics,
        answers_output_path=settings.paths.baseline_answers,
    )

    quality = run_data_quality_checks(clean_df, settings, report_name="baseline_quality")
    freshness = build_freshness_report(clean_df, settings, settings.paths.freshness_report)

    source_summary = {
        "source_api": settings.source_api,
        "query": settings.source_query,
        "filter": settings.source_filter,
        "max_results": settings.max_results,
        "raw_records": len(records),
        "clean_records": int(len(clean_df)),
        "raw_api_response_path": str(settings.paths.raw_api_response),
        "raw_records_path": str(settings.paths.raw_records_json),
        "clean_csv_path": str(settings.paths.clean_csv),
        "embeddings_path": str(settings.paths.embeddings_json),
        "test_set_samples": len(test_set),
    }
    generate_phase1_report(
        report_path=settings.paths.baseline_report,
        source_summary=source_summary,
        metrics=evaluation.summary,
        quality=quality,
        freshness=freshness,
    )
