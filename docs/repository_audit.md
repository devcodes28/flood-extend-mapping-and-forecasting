# Repository audit

Date: 2026-12-09

## Scope and checkpoint

The audit was performed before system expansion. The working tree was clean on branch `unet-optimization`, tracking `origin/unet-optimization`. A safe checkpoint was created as commit `0e9e9c43e415dd36ff0275b8583f2db7f08c601b` with message `chore: checkpoint current flood monitoring project before system expansion`. Because there were no pending changes, this is an empty checkpoint commit; no existing source, outputs, or data were altered.

## Current architecture

- `data_pipeline/` contains acquisition, inventory, spatial mask generation, and tile-generation scripts.
- `ml/spatial/` contains the PyTorch U-Net, tile dataset, preprocessing, training, metrics, and baselines.
- `frontend/` is a React/Vite dashboard using Leaflet and Recharts. It loads `frontend/public/data/flood_extent.geojson` as the Group E reference layer and currently drives charts and simulation from frontend data logic.
- `backend/app/main.py` is a minimal FastAPI service with only `/health`; no model-serving routes exist yet.
- `database/` contains a PostGIS initialization script, but no active persistence layer is wired into the application.
- `models/temporal_lstm/checkpoints/` and `models/spatial_unet/checkpoints/` are placeholders. Large data/model artifacts are intended to remain external or ignored.
- `notebooks/03_unet/03_unet_training.ipynb` documents the spatial training workflow.

## Working functionality

The repository contains the Group E spatial baseline integration: a GeoJSON prediction layer, a dashboard map titled “Flood extent — Group E model,” threshold `0.39`, 10 m pixel labeling, and an explicit note that it is a post-event Sentinel-2-assisted test-tile prediction rather than a live observation. The spatial training code supports channel groups, train-only normalization, masked labels, checkpoint resume, validation threshold selection, and one-time test scoring.

The dashboard also has rainfall, water-level/discharge, alert, weather, and time-stepped simulation panels. However, `frontend/src/data.js` currently describes the rainfall-runoff forecast as placeholder logic and the backend has no temporal inference endpoint, so the displayed LSTM forecast is not yet connected to a trained temporal model.

## Existing spatial model and results

The handoff documentation records the established Group E U-Net configuration and evaluation on rule-derived flood labels: 22 input channels, base width 32, seed 42, 40 epochs, best epoch 19, threshold about 0.39, IoU 0.773785, Dice 0.872468, precision 0.804951, and recall 0.952348. These are agreement scores with heuristic labels, not independent real-world flood accuracy. The committed GeoJSON is a large tracked artifact and is preserved.

The repository does not contain the original U-Net checkpoint, normalization files, arrays, or raw Sentinel imagery. G: was checked and is not mounted in this environment. Any new spatial loader must therefore use environment-configured external paths and must not assume local copies.

## Temporal data inventory

The two requested files are present under `data/raw/temporal/` but are ignored by the repository-wide `data/**` rule:

- `pathanamthitta_hydro_2018_2024.csv` — 50,345 bytes.
- `pathanamthitta_hydro_features.csv` — 683,445 bytes.

Their content, date coverage, sampling frequency, missingness, and leakage risks have not yet been computed in this audit phase; that is the next approved phase. No temporal model code exists under `ml/temporal/` yet.

## Missing or incomplete components

- Temporal ingestion, quality reporting, chronological splits, baselines, LSTM experiments, inference, evaluation, and artifact manifests.
- A data dictionary and machine-readable temporal quality report.
- A spatial inference interface that loads the external Group E checkpoint, exact normalization, channel order, invalid-pixel handling, and georeferenced metadata.
- Backend routes for metadata, forecasting, metrics, spatial inference, and simulation; request validation and model availability reporting.
- Frontend wiring to genuine temporal inference and clear simulated-vs-observed labeling.
- Automated tests for temporal, spatial inference, backend, and frontend behavior.
- Reproducible research result tables, plots, and final documentation.

## Risks and limitations

- G: Drive assets are unavailable here; no Group D/E retraining or checkpoint modification is authorized.
- The project handoff says the temporal branch previously lacked CWC discharge data. The actual CSVs must be inspected before selecting targets or horizons. Daily data cannot support 6-hour or 12-hour claims.
- Existing flood labels are heuristic and represent recession-stage open-water change, not independent ground truth.
- The current frontend's discharge view must not be presented as validated discharge forecasting until genuine discharge targets or a defensible calibration are available.
- Raw and large generated artifacts must remain outside Git; the current temporal CSVs are ignored and should be handled with care.

## Implementation plan after audit review

1. Inspect both temporal CSVs and generate the data dictionary and quality report.
2. Implement and evaluate leak-safe temporal baselines and LSTM models only for supported targets and horizons.
3. Add an external-asset spatial inference contract without changing the Group E architecture or files.
4. Connect only the required model metadata/forecast interfaces to the existing dashboard.
5. Add focused tests, build the frontend, and generate research reports and figures.
6. Update README and methodology/limitations documentation with measured results and unavailable capabilities.

## Audit conclusion

The spatial baseline and dashboard integration are present and should be preserved. The temporal branch and production inference interfaces are incomplete. The next phase is data inspection, not retraining the spatial model.
