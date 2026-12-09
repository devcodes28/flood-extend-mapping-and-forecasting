import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from ml.temporal.metrics import regression_metrics
from ml.temporal.preprocessing import build_observation_features, chronological_split, load_daily_csv


class TemporalSmokeTests(unittest.TestCase):
    def test_daily_loading_and_split(self):
        df = build_observation_features(load_daily_csv(ROOT / 'data/raw/temporal/pathanamthitta_hydro_features.csv'))
        self.assertEqual(len(df), 2557)
        self.assertEqual((df.timestamp.diff().dropna().dt.days == 1).all(), True)
        train, validation, test = chronological_split(df)
        self.assertLess(train.timestamp.max(), validation.timestamp.min())
        self.assertLess(validation.timestamp.max(), test.timestamp.min())

    def test_metrics(self):
        result = regression_metrics([1, 2, 3], [1, 2, 4])
        self.assertEqual(result['n'], 3)
        self.assertAlmostEqual(result['rmse_m'], 0.577350269, places=6)


if __name__ == '__main__':
    unittest.main()
