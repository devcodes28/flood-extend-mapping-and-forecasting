from pathlib import Path
import json
from fastapi import FastAPI
from .spatial_metadata import get_spatial_metadata

app = FastAPI(title="Pamba Flood API", version="0.1.0")
ROOT = Path(__file__).resolve().parents[2]

@app.get("/health")
def health():
    return {"status": "ok"}

@app.get("/models/spatial")
def spatial_model_metadata():
    return get_spatial_metadata()

@app.get("/models/temporal")
def temporal_model_metadata():
    p = ROOT / "results" / "temporal" / "lstm_daily" / "evaluation.json"
    if not p.exists():
        return {"available": False, "reason": "No temporal evaluation artifact found"}
    data = json.loads(p.read_text(encoding="utf-8"))
    return {"available": True, "target": "water_level_m", "unit": "m",
            "frequency": "daily", "horizons_days": [1, 2, 3, 7],
            "train_period": data.get("train_period"), "test_period": data.get("test_period"),
            "results": data.get("results", {})}
