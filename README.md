# Pamba Flood Monitoring and Forecasting

Research-quality flood monitoring for the Pamba River Basin, combining a preserved Group E spatial U-Net reference layer with a reproducible daily water-level LSTM.

## What works

- React/Vite dashboard with Group E flood-extent GeoJSON, rainfall, river-level, alerts, weather, and clearly labelled simulation views.
- Group E external-checkpoint inference contract using the exact 22-channel `e_s2post` preprocessing, Group D normalization values, and threshold 0.39.
- Daily water-level LSTM forecasts for 1-, 2-, 3-, and 7-day horizons.
- FastAPI endpoints for health, model metadata, and validated temporal forecasts.
- Chronological, leak-aware data preparation, persistence comparison, metrics, research summaries, and presentation figures.

## Important limitations

The temporal data is daily. Hourly, 6-hour, and 12-hour forecasting are unsupported. No valid discharge target or rating curve is available, so discharge values in the dashboard are explicitly illustrative. Group E metrics measure agreement with heuristic flood labels, not independent real-world flood accuracy. The U-Net checkpoint and satellite assets remain outside Git on Google Drive.

## Repository layout

```text
backend/       FastAPI service
data/          local temporal inputs; raw/spatial assets stay external
docs/           audit, methodology, evaluation, limitations, run guide
frontend/       React/Vite dashboard
ml/spatial/    U-Net preprocessing and external inference interface
ml/temporal/   daily LSTM preprocessing, training, metrics, inference
results/       committed summaries, figures, and evaluation JSON
tests/         Python smoke and endpoint tests
```

## Setup

Use Python 3.11+ with PyTorch installed in `.venv`, and Node.js for the dashboard. The temporal CSVs belong in `data/raw/temporal/`. Do not copy Google Drive satellite arrays or checkpoints into the repository.

Configure the external Group E run locally:

```powershell
$env:UNET_ASSET_ROOT="G:\My Drive\pamba_flood_processed\group_e_s2_post_v1\runs\unet_e_s2post_s42"
```

The folder must contain `best.pt` and `norm_used.json`. See [docs/local_run.md](docs/local_run.md) for details.

## Run

Train the daily LSTM:

```powershell
.venv\Scripts\python.exe ml\temporal\train.py --epochs 20
```

Start the API:

```powershell
.venv\Scripts\python.exe -m uvicorn app.main:app --app-dir backend --reload
```

Start the frontend:

```powershell
cd frontend
npm install
npm run dev
```

API endpoints are `/health`, `/models/spatial`, `/models/temporal`, and `POST /forecast`. The forecast request requires exactly 14 rows of the feature order defined in `ml/temporal/inference.py` and a supported daily horizon.

## Verification

```powershell
.venv\Scripts\python.exe -m unittest discover -s tests -v
cd frontend
npm run lint
npm run build
```

## Results and documentation

- [Repository audit](docs/repository_audit.md)
- [Data dictionary](docs/data_dictionary.md)
- [Model methodology](docs/model_methodology.md)
- [Evaluation](docs/evaluation.md)
- [Limitations](docs/limitations.md)
- [Model comparison](results/project_model_comparison.json)
- [Presentation figures](results/figures/)
