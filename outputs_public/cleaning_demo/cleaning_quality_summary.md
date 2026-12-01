# Synthetic Data Cleaning Quality Summary

Independent 3-day fictional activity-log cleaning demonstration (`2024-03-01` through `2024-03-03` UTC). This mini-case is separate from the 60-day (`2024-01-01`–`2024-02-29`) portfolio summary dataset.

## Row & Value Audit

| Metric | Count |
| :--- | ---: |
| Raw input rows | 16 |
| Exact duplicate rows removed | 2 |
| Invalid / unparseable timestamps removed | 2 |
| Cleaned valid rows retained | 12 |
| Outliers nulled to missing (`active_energy_kcal`: 2, `heart_rate_bpm`: 3, `step_count`: 1) | 6 |
| Genuine missing cells preserved (`active_energy_kcal`: 1, `heart_rate_bpm`: 3, `step_count`: 0) | 4 |
| Daily UTC summary rows | 3 |

## Cleaning Rules & Missing-Value Policy

- **Exact duplicates removed:** Identical duplicate rows (`R001`, `R005`) are dropped while keeping the first occurrence.
- **UTC normalization & invalid timestamp drop:** Timezone-aware timestamps are converted to UTC (crossing midnight where applicable, e.g., `2024-03-01T21:30:00-05:00` -> `2024-03-02T02:30:00Z`), and invalid dates/strings (`2024-02-30T10:00:00Z`, `not-a-timestamp`) are dropped.
- **Outlier nulling without losing valid sibling fields:** Out-of-range metrics (`heart_rate_bpm` `< 25` or `> 240`, `active_energy_kcal` `< 0` or `> 10,000`, `step_count` `< 0`) are set to empty rather than dropping valid columns in the same row.
- **Why missing values are never filled with zero:** Filling missing or nulled heart-rate readings with `0` creates physiologically impossible `0 bpm` values and pulls down daily averages. When `2024-03-03` has zero valid heart-rate readings after preserving genuine missing cells and nulling `295 bpm`, `mean_heart_rate_bpm` stays empty rather than reporting `0.0`.
