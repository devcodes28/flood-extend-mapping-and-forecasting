# Temporal data quality report

Inspection date: 2026-12-09

## Summary

- Both files parse successfully.
- The base table has 2,422 rows and 3 columns.
- The feature table has 2,557 rows and 29 columns.
- Both span 2018-01-01 through 2024-12-31.
- The feature table is a complete daily calendar: all 2,556 successive intervals are one day.
- The base table has 2,378 one-day intervals and 44 gaps, including 38 two-day gaps and four longer gaps.
- Neither table has duplicate dates or invalid date values.
- The feature table contains 135 dates absent from the base table.

## Missingness

The base file has zero missing values. In the feature file, gauge-derived fields have 135 missing rows. `water_level_source` identifies 2,422 `gauge` rows, 48 `interpolated` rows, and 87 `missing_block` rows. The event flags for Pamba, Periyar, and Bharathapuzha are constant zero.

## Target and horizon decision

`water_level_m` is the only supported observed target. The data is daily, so evaluation will use 1-, 2-, 3-, and 7-day horizons. No hourly data or discharge target was found; 6-hour, 12-hour, 24-hour, and discharge claims are unavailable.

## Leakage risks

The feature table contains precomputed interpolation, lag, rolling, and anomaly columns. Interpolation can use future observations; rolling windows and anomalies can use full-period statistics. These columns will therefore be recomputed or restricted to information available at each forecast issue time, with scalers and any aggregate statistics fitted on training data only. The event flags are unusable as targets because they are constant.

## File-level results

| File | Rows | Columns | Missing cells | Duplicate dates | Frequency |
|---|---:|---:|---:|---:|---|
| `pathanamthitta_hydro_2018_2024.csv` | 2,422 | 3 | 0 | 0 | Mostly daily, 44 gaps |
| `pathanamthitta_hydro_features.csv` | 2,557 | 29 | 2,476 | 0 | Daily, complete calendar |

The exact per-column missing counts are recorded in `data_quality_report.json`.
