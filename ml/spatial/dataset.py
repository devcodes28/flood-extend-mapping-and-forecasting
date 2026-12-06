"""PyTorch Dataset over the tile .npy files (memory-mapped)."""
import numpy as np
import torch
from torch.utils.data import Dataset
from common import prepare, augment


class TileDataset(Dataset):
    def __init__(self, tiles_dir, split, group, mean, std, augment_data=False, seed=42):
        self.x = np.load(f"{tiles_dir}/{split}_x.npy", mmap_mode="r")
        self.y = np.load(f"{tiles_dir}/{split}_y.npy", mmap_mode="r")
        assert len(self.x) == len(self.y)
        self.group, self.mean, self.std = group, mean, std
        self.aug, self.seed, self.epoch = augment_data, seed, 0

    def set_epoch(self, e):
        self.epoch = e

    def __len__(self):
        return len(self.x)

    def __getitem__(self, i):
        x = prepare(np.asarray(self.x[i], dtype=np.float32), self.group, self.mean, self.std)
        y = np.asarray(self.y[i])
        if self.aug:
            rng = np.random.default_rng(self.seed * 1_000_003 + self.epoch * 10_007 + i)
            x, y = augment(x, y, rng)
        return torch.from_numpy(x), torch.from_numpy(y.astype(np.int64))
