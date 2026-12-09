import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'backend'))

from app.main import app, health, spatial_model_metadata, temporal_model_metadata


class BackendSmokeTests(unittest.TestCase):
    def test_routes(self):
        paths = {route.path for route in app.routes}
        self.assertTrue({'/health', '/models/spatial', '/models/temporal'} <= paths)

    def test_metadata(self):
        self.assertEqual(health()['status'], 'ok')
        self.assertEqual(temporal_model_metadata()['horizons_days'], [1, 2, 3, 7])
        self.assertFalse(spatial_model_metadata()['checkpoint_available'])


if __name__ == '__main__':
    unittest.main()
