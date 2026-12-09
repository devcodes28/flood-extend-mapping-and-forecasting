# Limitations

- Temporal observations are daily; 6-hour, 12-hour, and hourly forecasting is unsupported.
- No genuine discharge target or validated rating curve is available, so discharge forecasting is disabled.
- Flood event flags are constant zero in the supplied feature table.
- Spatial labels are heuristic open-water change labels from recession-stage imagery, not independent ground truth.
- The Group E checkpoint and raw imagery are on an unavailable G: drive and are not bundled with this repository.
- The current LSTM is a compact first experiment; further tuning, rolling-origin evaluation, uncertainty calibration, and independent event validation remain appropriate.
