# Phase 1 Baseline Report

## Source Summary
- source_api: Crossref REST API
- query: agentic retrieval augmented generation large language model
- filter: from-pub-date:2025-12-12,has-abstract:true
- max_results: 24
- raw_records: 23
- clean_records: 23
- raw_api_response_path: D:\thao\d\Vin-AI\Day-10-Data-Pipeline-Data-Observability\data\raw\crossref_response.json
- raw_records_path: D:\thao\d\Vin-AI\Day-10-Data-Pipeline-Data-Observability\data\raw\crossref_records.json
- clean_csv_path: D:\thao\d\Vin-AI\Day-10-Data-Pipeline-Data-Observability\data\clean\papers_clean.csv
- embeddings_path: D:\thao\d\Vin-AI\Day-10-Data-Pipeline-Data-Observability\data\embeddings\papers_embeddings.json
- test_set_samples: 18

## Evaluation Metrics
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

## Data Quality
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

## Freshness
- latest_published: 2026-06-02
- oldest_published: 2025-12-19
- stale_rows: 0
- total_rows: 23
- freshness_threshold_days: 180
- is_fresh: True
