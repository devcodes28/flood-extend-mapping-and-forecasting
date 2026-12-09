from pathlib import Path
import json, os
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from .spatial_metadata import get_spatial_metadata
from ml.temporal.inference import forecast

app = FastAPI(title='Pamba Flood API', version='0.2.0')
ROOT = Path(__file__).resolve().parents[2]
app.add_middleware(CORSMiddleware, allow_origins=['http://localhost:5173', 'http://127.0.0.1:5173', 'http://localhost:5174', 'http://127.0.0.1:5174'], allow_credentials=False, allow_methods=['GET', 'POST'], allow_headers=['*'])

class ForecastRequest(BaseModel):
    horizon_days: int = Field(ge=1, le=7)
    sequence: list[list[float]]

@app.get('/health')
def health(): return {'status': 'ok'}

@app.get('/models/spatial')
def spatial_model_metadata(): return get_spatial_metadata()

@app.get('/models/temporal')
def temporal_model_metadata():
    p = ROOT / 'results' / 'temporal' / 'lstm_daily' / 'evaluation.json'
    if not p.exists(): return {'available': False, 'reason': 'No temporal evaluation artifact found'}
    data = json.loads(p.read_text(encoding='utf-8'))
    return {'available': True, 'target': 'water_level_m', 'unit': 'm', 'frequency': 'daily',
            'horizons_days': [1, 2, 3, 7], 'train_period': data.get('train_period'),
            'test_period': data.get('test_period'), 'results': data.get('results', {})}

@app.post('/forecast')
def temporal_forecast(request: ForecastRequest):
    if request.horizon_days not in (1, 2, 3, 7):
        raise HTTPException(400, 'Supported horizons are 1, 2, 3, and 7 days')
    root = os.environ.get('TEMPORAL_MODEL_ROOT', str(ROOT / 'results' / 'temporal' / 'lstm_daily'))
    try: return forecast(request.sequence, root, request.horizon_days)
    except (ValueError, FileNotFoundError) as exc: raise HTTPException(400, str(exc)) from exc
