from __future__ import annotations

from pathlib import Path

import pandas as pd

from core.config import load_settings
from core.utils import now_utc, read_json, write_csv, write_json
from evaluation import build_test_set, compute_test_set_metadata, evaluate_pipeline
from ingestion import build_clean_dataframe, corrupt_clean_dataframe, fetch_source_records, load_raw_records
from observability import build_freshness_report, generate_corruption_report, run_data_quality_checks
from pipelines.phase1 import main as run_phase1
from retrieval import LocalEmbeddingIndex


def _baseline_artifacts_are_current(settings) -> bool:
    required_paths = [
        settings.paths.clean_json,
        settings.paths.eval_testset,
        settings.paths.baseline_metrics,
        settings.paths.freshness_report,
        settings.paths.quality_dir / "baseline_quality.json",
    ]
    if not all(path.exists() for path in required_paths):
        return False

    baseline_clean_df = pd.DataFrame(read_json(settings.paths.clean_json))
    expected_test_set = build_test_set(baseline_clean_df, output_path=None)
    expected_metadata = compute_test_set_metadata(expected_test_set, output_path=settings.paths.eval_testset)
    current_test_set = read_json(settings.paths.eval_testset)
    current_metadata = compute_test_set_metadata(current_test_set, output_path=settings.paths.eval_testset)
    if current_metadata != expected_metadata:
        return False

    baseline_metrics = read_json(settings.paths.baseline_metrics)
    metadata_matches = all(
        baseline_metrics.get(key) == expected_metadata[key]
        for key in ("test_set_size", "test_set_path", "schema_version", "test_set_signature")
    )
    return metadata_matches and baseline_metrics.get("samples") == expected_metadata["test_set_size"]


def _ensure_baseline_artifacts(settings) -> None:
    if _baseline_artifacts_are_current(settings):
        return
    run_phase1()


def _save_dataframe(df: pd.DataFrame, csv_path, json_path) -> None:
    write_csv(df, csv_path)
    write_json(json_path, df.to_dict(orient="records"))


def _load_raw_for_repair(settings):
    if settings.paths.raw_records_json.exists():
        return load_raw_records(settings.paths.raw_records_json)
    return fetch_source_records(settings)


def main() -> None:
    """TODO(student): xay dung corruption -> evaluate -> repair -> compare flow.

    Pseudo-code:
    1. Load baseline metrics va clean dataset.
    2. Tao corrupted dataframe.
    3. Save corrupted artifacts.
    4. Rebuild index va evaluate.
    5. Run quality checks/freshness tren corrupted data.
    6. Repair lai tu raw records.
    7. Evaluate repaired dataset.
    8. Tao comparison report.
    """
    settings = load_settings(Path.cwd())
    _ensure_baseline_artifacts(settings)

    baseline_metrics = read_json(settings.paths.baseline_metrics)
    baseline_quality = read_json(settings.paths.quality_dir / "baseline_quality.json")
    baseline_freshness = read_json(settings.paths.freshness_report)
    baseline_clean_df = pd.DataFrame(read_json(settings.paths.clean_json))

    corrupted_df = corrupt_clean_dataframe(baseline_clean_df, settings.paths.corruption_log)
    _save_dataframe(corrupted_df, settings.paths.corrupted_clean_csv, settings.paths.corrupted_clean_json)

    corrupted_index = LocalEmbeddingIndex.build(
        df=corrupted_df,
        settings=settings,
        embeddings_output_path=settings.paths.corrupted_embeddings_json,
    )
    corrupted_bundle = evaluate_pipeline(
        settings=settings,
        index=corrupted_index,
        test_set_path=settings.paths.eval_testset,
        metrics_output_path=settings.paths.corrupted_metrics,
        answers_output_path=settings.paths.corrupted_answers,
    )
    corrupted_quality = run_data_quality_checks(corrupted_df, settings, report_name="corrupted_quality")
    corrupted_freshness = build_freshness_report(
        corrupted_df,
        settings,
        settings.paths.quality_dir / "freshness_report_corrupted.json",
    )

    repaired_records = _load_raw_for_repair(settings)
    repaired_df = build_clean_dataframe(repaired_records, now_utc())
    _save_dataframe(repaired_df, settings.paths.repaired_clean_csv, settings.paths.repaired_clean_json)

    repaired_index = LocalEmbeddingIndex.build(
        df=repaired_df,
        settings=settings,
        embeddings_output_path=settings.paths.repaired_embeddings_json,
    )
    repaired_bundle = evaluate_pipeline(
        settings=settings,
        index=repaired_index,
        test_set_path=settings.paths.eval_testset,
        metrics_output_path=settings.paths.repaired_metrics,
        answers_output_path=settings.paths.repaired_answers,
    )
    repaired_quality = run_data_quality_checks(repaired_df, settings, report_name="repaired_quality")
    repaired_freshness = build_freshness_report(
        repaired_df,
        settings,
        settings.paths.quality_dir / "freshness_report_repaired.json",
    )

    generate_corruption_report(
        report_path=settings.paths.comparison_report,
        baseline_metrics=baseline_metrics,
        corrupted_metrics=corrupted_bundle.summary,
        repaired_metrics=repaired_bundle.summary,
        baseline_quality=baseline_quality,
        corrupted_quality=corrupted_quality,
        repaired_quality=repaired_quality,
        baseline_freshness=baseline_freshness,
        corrupted_freshness=corrupted_freshness,
        repaired_freshness=repaired_freshness,
    )
