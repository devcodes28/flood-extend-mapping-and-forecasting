import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'backend'))

from app.main import app, health, spatial_model_metadata, temporal_model_metadata
from app.main import ForecastRequest, temporal_forecast
from ml.temporal.preprocessing import build_observation_features, load_daily_csv
from ml.temporal.inference import FEATURES


class BackendSmokeTests(unittest.TestCase):
    def test_routes(self):
        paths = {route.path for route in app.routes}
        self.assertTrue({'/health', '/models/spatial', '/models/temporal'} <= paths)

    def test_metadata(self):
        self.assertEqual(health()['status'], 'ok')
        self.assertEqual(temporal_model_metadata()['horizons_days'], [1, 2, 3, 7])
        self.assertFalse(spatial_model_metadata()['checkpoint_available'])

    def test_forecast(self):
        df = build_observation_features(load_daily_csv(ROOT / 'data/raw/temporal/pathanamthitta_hydro_features.csv')).dropna().tail(14)
        request = ForecastRequest(horizon_days=1, sequence=df[FEATURES].to_numpy().tolist())
        result = temporal_forecast(request)
        self.assertEqual(result['horizon_days'], 1)
        self.assertEqual(result['unit'], 'm')

    def test_forecast_rejects_unsupported_horizon(self):
        request = ForecastRequest(horizon_days=6, sequence=[[0.0] * 10] * 14)
        with self.assertRaises(Exception):
            temporal_forecast(request)


if __name__ == '__main__':
    unittest.main()
