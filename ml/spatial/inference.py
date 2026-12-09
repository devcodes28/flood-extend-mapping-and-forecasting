"""External-asset Group E inference contract."""
import os
from dataclasses import dataclass
from pathlib import Path
import numpy as np
from .common import load_norm, n_channels, prepare

@dataclass(frozen=True)
class SpatialConfig:
    group: str = 'e_s2post'
    threshold: float = 0.39
    model_version: str = 'Group E - post-event Sentinel-2-assisted U-Net'
    @property
    def channels(self): return 22 if self.group == 'e_s2post' else n_channels(self.group)

def asset_paths():
    root = os.environ.get('UNET_ASSET_ROOT')
    checkpoint = os.environ.get('UNET_CHECKPOINT_PATH')
    normalization = os.environ.get('UNET_NORMALIZATION_PATH')
    if root:
        root = Path(root); checkpoint = checkpoint or str(root / 'best.pt'); normalization = normalization or str(root / 'norm_used.json')
    return {'checkpoint': Path(checkpoint) if checkpoint else None, 'normalization': Path(normalization) if normalization else None}

def metadata(config=SpatialConfig()):
    paths = asset_paths()
    return {'model': config.model_version, 'group': config.group, 'input_channels': config.channels,
            'threshold': config.threshold, 'checkpoint_configured': bool(paths['checkpoint']),
            'checkpoint_available': bool(paths['checkpoint'] and paths['checkpoint'].exists()),
            'normalization_configured': bool(paths['normalization']),
            'normalization_available': bool(paths['normalization'] and paths['normalization'].exists()),
            'external_assets_required': True, 'prediction_layer_is_live': False}

def load_model(config=SpatialConfig(), device='cpu'):
    paths = asset_paths()
    missing = [k for k in ('checkpoint','normalization') if not paths[k] or not paths[k].exists()]
    if missing: raise FileNotFoundError('Group E external assets unavailable: ' + ', '.join(missing))
    import torch
    from .unet import UNet
    norm = __import__('json').load(open(paths['normalization']))
    if config.group == 'e_s2post':
        import numpy as np
        mean = np.asarray(norm['group_d_mean'], dtype=np.float32)
        std = np.asarray(norm['group_d_std'], dtype=np.float32)
    else:
        mean, std = load_norm(paths['normalization'].parent)
    model = UNet(config.channels, base=32).to(device)
    state = torch.load(paths['checkpoint'], map_location=device)
    model.load_state_dict(state.get('model', state), strict=True); model.eval()
    return model, mean, std

def predict_tiles(raw_tiles, model, mean, std, config=SpatialConfig(), device='cpu'):
    import torch
    def prepare_group_e(x):
        if config.group != 'e_s2post': return prepare(x, config.group, mean, std)
        base = prepare(x[:7], 'd', mean, std)
        return np.concatenate([base, x[7:14]], axis=0).astype(np.float32)
    prepared = np.stack([prepare_group_e(np.asarray(x, dtype=np.float32)) for x in raw_tiles])
    valid = np.isfinite(raw_tiles[:, 0])
    with torch.no_grad(): prob = torch.sigmoid(model(torch.from_numpy(prepared).to(device))).cpu().numpy()[:, 0]
    return np.where(valid, prob, 0.0).astype(np.float32)
