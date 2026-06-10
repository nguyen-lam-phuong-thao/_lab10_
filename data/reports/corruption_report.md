# Corruption Comparison Report

## Comparison Summary
| Metric | Baseline | Corrupted | Repaired |
| --- | --- | --- | --- |
| retrieval_hit_rate | 0.9444 | 0.6111 | 0.9444 |
| mean_token_f1 | 0.7272 | 0.2457 | 0.5708 |
| judge_accuracy | 0.6667 | 0.2222 | 0.5556 |
| mean_judge_score | 3.6667 | 1.7778 | 3 |
| data_quality | pass | fail | pass |
| freshness | fresh | stale | fresh |

## Conclusions
- corruption_degraded_pipeline: True
- repair_recovered_pipeline: True
- retrieval_hit_rate_delta_corrupted_vs_baseline: -0.3333
- mean_token_f1_delta_corrupted_vs_baseline: -0.4815
- retrieval_hit_rate_delta_repaired_vs_baseline: 0.0000
- mean_token_f1_delta_repaired_vs_baseline: -0.1564

## Baseline Metrics
- samples: 18
- retrieval_hit_rate: 0.9444
- mean_token_f1: 0.7272
- judge_accuracy: 0.6667
- mean_judge_score: 3.6667
- test_set_size: 18
- test_set_path: D:\thao\d\Vin-AI\Day-10-Data-Pipeline-Data-Observability\data\eval\test_set.json
- schema_version: v2
- test_set_signature: 762d4cf0db9ab7efe644f88063b455745a923238a8a8938b44873b9612e8d90d
- ragas:
  - skipped: Set RUN_RAGAS=1 to enable the slower Ragas pass.

## Corrupted Metrics
- samples: 18
- retrieval_hit_rate: 0.6111
- mean_token_f1: 0.2457
- judge_accuracy: 0.2222
- mean_judge_score: 1.7778
- test_set_size: 18
- test_set_path: D:\thao\d\Vin-AI\Day-10-Data-Pipeline-Data-Observability\data\eval\test_set.json
- schema_version: v2
- test_set_signature: 762d4cf0db9ab7efe644f88063b455745a923238a8a8938b44873b9612e8d90d
- ragas:
  - skipped: Set RUN_RAGAS=1 to enable the slower Ragas pass.

## Repaired Metrics
- samples: 18
- retrieval_hit_rate: 0.9444
- mean_token_f1: 0.5708
- judge_accuracy: 0.5556
- mean_judge_score: 3
- test_set_size: 18
- test_set_path: D:\thao\d\Vin-AI\Day-10-Data-Pipeline-Data-Observability\data\eval\test_set.json
- schema_version: v2
- test_set_signature: 762d4cf0db9ab7efe644f88063b455745a923238a8a8938b44873b9612e8d90d
- ragas:
  - skipped: Set RUN_RAGAS=1 to enable the slower Ragas pass.

## Baseline Quality
- report_name: baseline_quality
- total_rows: 23
- all_passed: True
- checks:
  - row_count_positive: passed=True
    - row_count: 23
  - paper_id_not_null: passed=True
    - null_paper_ids: 0
  - paper_id_unique: passed=True
    - duplicate_paper_ids: 0
  - title_not_null: passed=True
    - null_titles: 0
  - summary_length: passed=True
    - min_summary_chars: 80
    - too_short_rows: 0
  - freshness_threshold: passed=True
    - threshold_days: 180
    - stale_rows: 0

## Corrupted Quality
- report_name: corrupted_quality
- total_rows: 23
- all_passed: False
- checks:
  - row_count_positive: passed=True
    - row_count: 23
  - paper_id_not_null: passed=True
    - null_paper_ids: 0
  - paper_id_unique: passed=False
    - duplicate_paper_ids: 2
  - title_not_null: passed=True
    - null_titles: 0
  - summary_length: passed=False
    - min_summary_chars: 80
    - too_short_rows: 4
  - freshness_threshold: passed=False
    - threshold_days: 180
    - stale_rows: 2

## Repaired Quality
- report_name: repaired_quality
- total_rows: 23
- all_passed: True
- checks:
  - row_count_positive: passed=True
    - row_count: 23
  - paper_id_not_null: passed=True
    - null_paper_ids: 0
  - paper_id_unique: passed=True
    - duplicate_paper_ids: 0
  - title_not_null: passed=True
    - null_titles: 0
  - summary_length: passed=True
    - min_summary_chars: 80
    - too_short_rows: 0
  - freshness_threshold: passed=True
    - threshold_days: 180
    - stale_rows: 0

## Baseline Freshness
- latest_published: 2026-06-02
- oldest_published: 2025-12-19
- stale_rows: 0
- total_rows: 23
- freshness_threshold_days: 180
- is_fresh: True

## Corrupted Freshness
- latest_published: 2026-05-31
- oldest_published: 2020-01-01
- stale_rows: 2
- total_rows: 23
- freshness_threshold_days: 180
- is_fresh: False

## Repaired Freshness
- latest_published: 2026-06-02
- oldest_published: 2025-12-19
- stale_rows: 0
- total_rows: 23
- freshness_threshold_days: 180
- is_fresh: True
