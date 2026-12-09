from pathlib import Path
import numpy as np
import torch
from .model import WaterLevelLSTM

FEATURES = ['water_level_m','rainfall_mm','rain_lag1','rain_lag2','rain_rolling3','rain_rolling7','level_lag1','level_lag2','month_sin','month_cos']

def load_checkpoint(root, horizon, device='cpu'):
    path = Path(root) / f'horizon_{int(horizon)}d' / 'best.pt'
    if not path.exists(): raise FileNotFoundError(f'No temporal checkpoint for {horizon}-day horizon: {path}')
    ck = torch.load(path, map_location=device)
    model = WaterLevelLSTM(len(ck['features']), ck['config']['hidden'], ck['config']['layers']).to(device)
    model.load_state_dict(ck['model']); model.eval()
    return model, ck

def forecast(sequence, root, horizon, device='cpu'):
    model, ck = load_checkpoint(root, horizon, device)
    if len(sequence) != ck['sequence_length']: raise ValueError(f"sequence must contain exactly {ck['sequence_length']} rows")
    arr = np.asarray(sequence, dtype=np.float32)
    if arr.shape != (ck['sequence_length'], len(ck['features'])): raise ValueError(f"each row must contain {len(ck['features'])} features in order: {ck['features']}")
    mean = np.array([ck['mean'][f] for f in ck['features']], dtype=np.float32)
    std = np.array([ck['std'][f] for f in ck['features']], dtype=np.float32)
    if not np.isfinite(arr).all(): raise ValueError('sequence contains non-finite values')
    x = torch.from_numpy((arr - mean) / std).unsqueeze(0)
    with torch.no_grad(): value = float(model(x).item())
    return {'water_level_m': value, 'horizon_days': int(horizon), 'target': 'water_level_m', 'unit': 'm'}
