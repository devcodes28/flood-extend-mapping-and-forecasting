from dataclasses import dataclass


@dataclass(frozen=True)
class TemporalConfig:
    target: str = "water_level_m"
    horizons: tuple = (1, 2, 3, 7)
    train_fraction: float = 0.70
    validation_fraction: float = 0.15
    sequence_length: int = 14
    seed: int = 42


SUPPORTED_HORIZONS = (1, 2, 3, 7)
