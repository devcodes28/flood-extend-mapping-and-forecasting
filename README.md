# Pamba Flood

Deep learning flood extent mapping and daily water-level forecasting for the Pamba River Basin.

## Current capabilities

The repository contains the existing Group E U-Net dashboard reference layer and a daily water-level LSTM pipeline. Temporal data supports 1-, 2-, 3-, and 7-day forecasts. It does not support hourly forecasting or discharge prediction.

Run the temporal experiment:

```powershell
.venv\Scripts\python.exe ml\temporal\train.py --epochs 20
```

Run tests and build the dashboard:

```powershell
.venv\Scripts\python.exe -m unittest discover -s tests -v
cd frontend; npm run lint; npm run build
```

The Group E checkpoint remains external. Configure `UNET_ASSET_ROOT`, or both `UNET_CHECKPOINT_PATH` and `UNET_NORMALIZATION_PATH`, to enable spatial inference. Do not copy G: drive datasets or checkpoints into Git.

See `docs/repository_audit.md`, `docs/data_dictionary.md`, `docs/evaluation.md`, and `docs/limitations.md` for results and constraints.
