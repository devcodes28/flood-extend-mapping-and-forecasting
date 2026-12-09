# Temporal data dictionary

Date inspected: 2026-12-09

## Sources and coverage

The temporal inputs are local CSV exports supplied for this project:

| File | Records | Coverage | Frequency | Role |
|---|---:|---|---|---|
| `data/raw/temporal/pathanamthitta_hydro_2018_2024.csv` | 2,422 | 2018-01-01 to 2024-12-31 | Daily observations with 44 missing calendar dates | Complete observed water-level/rainfall subset |
| `data/raw/temporal/pathanamthitta_hydro_features.csv` | 2,557 | 2018-01-01 to 2024-12-31 | Complete daily calendar | Feature-engineered modelling table |

The two files overlap on all 2,422 dates in the base file. The feature table contains 135 additional dates where gauge water level is unavailable. There are no duplicate dates or invalid date parses. No hourly observations were found in these files.

## Columns

| Column | Meaning / units | Modelling notes |
|---|---|---|
| `date`, `datetime` | Observation date/time | Daily timestamps; `datetime` duplicates `date` at midnight |
| `water_level_m` | Gauge water level, metres | Primary supported target; 135 missing values in feature table |
| `water_level_m_interpolated` | Water level with short gaps filled | Equals observed values where both exist; must not be used as an unquestioned ground-truth target |
| `gauge_mm` | Gauge rainfall, millimetres/day | 135 missing values, aligned with missing water-level rows |
| `era5_mm` | ERA5 rainfall, millimetres/day | Complete in feature table |
| `era5_corrected` | Corrected ERA5 rainfall, millimetres/day | Complete; correction provenance should be retained |
| `rain_fused_mm` | Fused rainfall, millimetres/day | 135 missing values |
| `rainfall_mm` | Selected rainfall feature, millimetres/day | Complete; numerically matches ERA5 in this file |
| `wl_t-1`, `wl_t-2` | Previous-day water-level features, metres | Lag features; initial/missing-gauge rows are missing |
| `rain_lag1`, `rain_lag2` | Previous-day rainfall features, millimetres/day | Lag features; initial rows and missing source rows are missing |
| `wl_lag1`, `wl_lag2` | Previous-day water-level lags, metres | Check availability at forecast issue time |
| `rain_ma3`, `wl_ma3` | Three-day moving averages | Potentially leakage-prone if calculated with centered windows; verify implementation before use |
| `rain_7day` | Seven-day rainfall aggregate | Potentially leakage-prone if centered; verify implementation |
| `rain_change`, `wl_change` | Change from prior value | Derived historical features |
| `rain_anomaly` | Rainfall anomaly, millimetres/day | Full-period mean appears to be used; recompute from training only for modelling |
| `month`, `day_of_week` | Calendar features | Available without future target leakage |
| `water_level_source` | `gauge`, `interpolated`, or `missing_block` | Must be retained for filtering/evaluation |
| `wl_short_gap`, `wl_long_gap` | Missingness indicators | Useful quality-control features, not targets |
| `flood_event_flag_pamba` | Pamba event flag | Constant zero in supplied file; unavailable as a target |
| `flood_event_flag_periyar`, `flood_event_flag_bharathapuzha` | Other basin event flags | Constant zero in supplied file; unavailable as targets |

## Missing values and limitations

The base file has no missing values. The feature table has 135 missing values in `water_level_m`, `gauge_mm`, and `rain_fused_mm`; 87 are marked `missing_block` and 48 are marked `interpolated`. Several derived lag and rolling features are also missing around these gaps. The supplied `water_level_m_interpolated` fills short gaps but does not fill the long missing block.

The event flags contain no positive examples. There is no genuine discharge target or defensible rating curve in the inspected files, so discharge forecasting and discharge metrics are unavailable. The supported target is daily water level in metres.

Because the observations are daily, the supported forecast horizons are 1, 2, 3, and 7 days. Six-hour, 12-hour, and 24-hour forecasts must not be claimed from this dataset. Rainfall inputs available at issue time must be distinguished from future rainfall; the initial reproducible pipeline will use historical rainfall features and explicit persistence/baseline comparisons.
