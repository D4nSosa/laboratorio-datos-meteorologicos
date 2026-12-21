import importlib.util
import sys
import unittest
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
spec = importlib.util.spec_from_file_location("ingestar_observaciones_smn", ROOT / "scripts/ingestar_observaciones_smn.py")
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)


class SMNIngestionTests(unittest.TestCase):
    def test_epoch_timestamp_and_station_values_are_normalized_without_promoting_quality(self):
        payload = [{
            "_id": "abc-1", "name": "Virasoro", "province": "Corrientes",
            "lat": "-28.536", "lon": "-56.02", "updated": 1797865200,
            "weather": {"temp": 29.2, "humidity": 70, "pressure": 1007.4, "wind_speed": 12, "visibility": 10}
        }]
        result = module.normalize(payload, datetime(2026, 12, 21, 15, 5, tzinfo=timezone.utc))
        self.assertEqual(result["station_count"], 1)
        self.assertEqual(result["record_count"], 5)
        self.assertEqual(result["records"][0]["source_id"], "smn")
        self.assertEqual(result["records"][0]["location"]["station_id"], "SMN:abc-1")
        self.assertEqual(result["records"][0]["quality"]["flag"], "unchecked")
        self.assertEqual(result["records"][0]["unit"], "Cel")

    def test_unknown_updated_timestamp_is_skipped_not_fabricated(self):
        result = module.normalize([{
            "_id": "x", "lat": -28, "lon": -56, "updated": 0,
            "weather": {"temp": 20}
        }], datetime(2026, 12, 21, tzinfo=timezone.utc))
        self.assertEqual(result["record_count"], 0)
        self.assertEqual(result["skipped"]["missing_timestamp"], 1)

    def test_invalid_coordinates_are_rejected(self):
        result = module.normalize([{
            "_id": "x", "lat": -128, "lon": -56, "updated": 1797865200,
            "weather": {"temp": 20}
        }])
        self.assertEqual(result["record_count"], 0)
        self.assertEqual(result["skipped"]["invalid_station"], 1)


if __name__ == "__main__":
    unittest.main()
