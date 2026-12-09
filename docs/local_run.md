# Local run guide

## Environment

Use the project virtual environment and install the Python requirements plus PyTorch. Copy `backend/.env.example` to a local `.env` only if needed; never commit that file. The Group E U-Net checkpoint and normalization assets must remain on external storage.

## Temporal experiment

```powershell
.venv\Scripts\python.exe ml\temporal\train.py --epochs 20
```

This writes evaluation JSON and ignored model/prediction artifacts under `results/temporal/lstm_daily/`.

## Backend

```powershell
.venv\Scripts\python.exe -m uvicorn app.main:app --app-dir backend --reload
```

Check `http://127.0.0.1:8000/health`, `/models/spatial`, and `/models/temporal`.

## Frontend

```powershell
cd frontend
npm install
npm run dev
```

Set `VITE_API_BASE` in the frontend environment when the API is not at `http://localhost:8000`. The dashboard retains the fixed Group E GeoJSON reference when external spatial assets are unavailable.

## Verification

```powershell
cd ..
.venv\Scripts\python.exe -m unittest discover -s tests -v
cd frontend
npm run lint
npm run build
```
