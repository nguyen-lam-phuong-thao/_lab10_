from __future__ import annotations

from typing import Any

from core.utils import write_text


def _format_scalar(value: Any) -> str:
    if isinstance(value, float):
        return f"{value:.4f}"
    return str(value)


def _format_dict_lines(payload: dict[str, Any]) -> list[str]:
    lines: list[str] = []
    for key, value in payload.items():
        if isinstance(value, dict):
            lines.append(f"- {key}:")
            for nested_key, nested_value in value.items():
                lines.append(f"  - {nested_key}: {_format_scalar(nested_value)}")
            continue
        if isinstance(value, list):
            if value and all(isinstance(item, dict) for item in value):
                lines.append(f"- {key}:")
                for item in value:
                    name = item.get("name", "item")
                    passed = item.get("passed")
                    details = item.get("details", {})
                    lines.append(f"  - {name}: passed={passed}")
                    if isinstance(details, dict):
                        for detail_key, detail_value in details.items():
                            lines.append(f"    - {detail_key}: {_format_scalar(detail_value)}")
                    else:
                        lines.append(f"    - details: {_format_scalar(details)}")
                continue
            lines.append(f"- {key}: {', '.join(_format_scalar(item) for item in value)}")
            continue
        lines.append(f"- {key}: {_format_scalar(value)}")
    return lines


def _metric_row(label: str, baseline: Any, corrupted: Any, repaired: Any) -> str:
    return f"| {label} | {_format_scalar(baseline)} | {_format_scalar(corrupted)} | {_format_scalar(repaired)} |"


def _quality_status(payload: dict[str, Any]) -> str:
    return "pass" if payload.get("all_passed") else "fail"


def _freshness_status(payload: dict[str, Any]) -> str:
    return "fresh" if payload.get("is_fresh") else "stale"


def _conclusion_lines(
    baseline_metrics: dict[str, Any],
    corrupted_metrics: dict[str, Any],
    repaired_metrics: dict[str, Any],
    baseline_quality: dict[str, Any],
    corrupted_quality: dict[str, Any],
    repaired_quality: dict[str, Any],
    baseline_freshness: dict[str, Any],
    corrupted_freshness: dict[str, Any],
    repaired_freshness: dict[str, Any],
) -> list[str]:
    baseline_hit = float(baseline_metrics.get("retrieval_hit_rate", 0.0))
    corrupted_hit = float(corrupted_metrics.get("retrieval_hit_rate", 0.0))
    repaired_hit = float(repaired_metrics.get("retrieval_hit_rate", 0.0))
    baseline_f1 = float(baseline_metrics.get("mean_token_f1", 0.0))
    corrupted_f1 = float(corrupted_metrics.get("mean_token_f1", 0.0))
    repaired_f1 = float(repaired_metrics.get("mean_token_f1", 0.0))

    corruption_degraded = (
        corrupted_hit < baseline_hit
        or corrupted_f1 < baseline_f1
        or _quality_status(corrupted_quality) != _quality_status(baseline_quality)
        or _freshness_status(corrupted_freshness) != _freshness_status(baseline_freshness)
    )
    repair_recovered = (
        repaired_hit >= corrupted_hit
        and repaired_f1 >= corrupted_f1
        and _quality_status(repaired_quality) == _quality_status(baseline_quality)
        and _freshness_status(repaired_freshness) == _freshness_status(baseline_freshness)
    )

    return [
        f"- corruption_degraded_pipeline: {corruption_degraded}",
        f"- repair_recovered_pipeline: {repair_recovered}",
        f"- retrieval_hit_rate_delta_corrupted_vs_baseline: {_format_scalar(corrupted_hit - baseline_hit)}",
        f"- mean_token_f1_delta_corrupted_vs_baseline: {_format_scalar(corrupted_f1 - baseline_f1)}",
        f"- retrieval_hit_rate_delta_repaired_vs_baseline: {_format_scalar(repaired_hit - baseline_hit)}",
        f"- mean_token_f1_delta_repaired_vs_baseline: {_format_scalar(repaired_f1 - baseline_f1)}",
    ]


def generate_phase1_report(
    report_path,
    source_summary: dict[str, Any],
    metrics: dict[str, Any],
    quality: dict[str, Any],
    freshness: dict[str, Any],
) -> None:
    """TODO(student): viet markdown report cho baseline phase.

    Pseudo-code:
    1. Gom source summary.
    2. In metrics retrieval/evaluation.
    3. In data quality va freshness.
    4. Ghi markdown vao report_path.
    """
    lines = [
        "# Phase 1 Baseline Report",
        "",
        "## Source Summary",
        *_format_dict_lines(source_summary),
        "",
        "## Evaluation Metrics",
        *_format_dict_lines(metrics),
        "",
        "## Data Quality",
        *_format_dict_lines(quality),
        "",
        "## Freshness",
        *_format_dict_lines(freshness),
        "",
    ]
    write_text(report_path, "\n".join(lines))


def generate_corruption_report(
    report_path,
    baseline_metrics: dict[str, Any],
    corrupted_metrics: dict[str, Any],
    repaired_metrics: dict[str, Any],
    baseline_quality: dict[str, Any],
    corrupted_quality: dict[str, Any],
    repaired_quality: dict[str, Any],
    baseline_freshness: dict[str, Any],
    corrupted_freshness: dict[str, Any],
    repaired_freshness: dict[str, Any],
) -> None:
    """TODO(student): viet markdown report so sanh baseline/corrupted/repaired."""
    lines = [
        "# Corruption Comparison Report",
        "",
        "## Comparison Summary",
        "| Metric | Baseline | Corrupted | Repaired |",
        "| --- | --- | --- | --- |",
        _metric_row("retrieval_hit_rate", baseline_metrics.get("retrieval_hit_rate"), corrupted_metrics.get("retrieval_hit_rate"), repaired_metrics.get("retrieval_hit_rate")),
        _metric_row("mean_token_f1", baseline_metrics.get("mean_token_f1"), corrupted_metrics.get("mean_token_f1"), repaired_metrics.get("mean_token_f1")),
        _metric_row("judge_accuracy", baseline_metrics.get("judge_accuracy"), corrupted_metrics.get("judge_accuracy"), repaired_metrics.get("judge_accuracy")),
        _metric_row("mean_judge_score", baseline_metrics.get("mean_judge_score"), corrupted_metrics.get("mean_judge_score"), repaired_metrics.get("mean_judge_score")),
        _metric_row("data_quality", _quality_status(baseline_quality), _quality_status(corrupted_quality), _quality_status(repaired_quality)),
        _metric_row("freshness", _freshness_status(baseline_freshness), _freshness_status(corrupted_freshness), _freshness_status(repaired_freshness)),
        "",
        "## Conclusions",
        *_conclusion_lines(
            baseline_metrics,
            corrupted_metrics,
            repaired_metrics,
            baseline_quality,
            corrupted_quality,
            repaired_quality,
            baseline_freshness,
            corrupted_freshness,
            repaired_freshness,
        ),
        "",
        "## Baseline Metrics",
        *_format_dict_lines(baseline_metrics),
        "",
        "## Corrupted Metrics",
        *_format_dict_lines(corrupted_metrics),
        "",
        "## Repaired Metrics",
        *_format_dict_lines(repaired_metrics),
        "",
        "## Baseline Quality",
        *_format_dict_lines(baseline_quality),
        "",
        "## Corrupted Quality",
        *_format_dict_lines(corrupted_quality),
        "",
        "## Repaired Quality",
        *_format_dict_lines(repaired_quality),
        "",
        "## Baseline Freshness",
        *_format_dict_lines(baseline_freshness),
        "",
        "## Corrupted Freshness",
        *_format_dict_lines(corrupted_freshness),
        "",
        "## Repaired Freshness",
        *_format_dict_lines(repaired_freshness),
        "",
    ]
    write_text(report_path, "\n".join(lines))
