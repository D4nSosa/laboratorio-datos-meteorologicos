import importlib.util
import unittest
from datetime import datetime, timezone, timedelta
from pathlib import Path

MODULE_PATH = Path(__file__).resolve().parents[1] / "scripts" / "auditar_estaciones_agroclima.py"
SPEC = importlib.util.spec_from_file_location("auditar_estaciones_agroclima", MODULE_PATH)
MODULE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)

class AgroClimaAuditTests(unittest.TestCase):
    def test_freshness_thresholds(self):
        now = datetime(2026, 12, 20, 12, 0, tzinfo=timezone.utc)
        self.assertEqual(MODULE.classify_freshness(now - timedelta(minutes=90), now)[0], "fresh")
        self.assertEqual(MODULE.classify_freshness(now - timedelta(hours=5), now)[0], "delayed")
        self.assertEqual(MODULE.classify_freshness(now - timedelta(days=2), now)[0], "stale")
        self.assertEqual(MODULE.classify_freshness(None, now)[0], "unknown")

    def test_parse_station_page_extracts_province_coordinates_and_cadence(self):
        page = """<h1>Estación: INTA EEA San Pedro</h1><p>Ubicación: San Pedro - Buenos Aires</p>
        <p>Coordenadas: <code>-33.737250, -59.794885</code></p>
        <p>Último registro 18-12-2026 17:39</p>
        <table><tr><th>Hora</th><th>Temperatura (°C)</th><th>Humedad (%)</th></tr>
        <tr><td>17:29</td><td>26.0</td><td>70</td></tr><tr><td>17:34</td><td>26.2</td><td>71</td></tr>
        <tr><td>17:39</td><td>27.3</td><td>74</td></tr></table>"""
        checked = datetime(2026, 12, 18, 21, 0, tzinfo=timezone.utc)
        result = MODULE.parse_station_page(page, {"station_id": 1490, "page_url": "https://example.test"}, checked)
        self.assertEqual(result["province_text"], "Buenos Aires")
        self.assertAlmostEqual(result["latitude"], -33.737250)
        self.assertEqual(result["freshness_status"], "fresh")
        self.assertEqual(result["sample_observation_count"], 3)
        self.assertEqual(result["estimated_sample_interval_minutes"], 5)
        self.assertEqual(len(result["canonical_observations"]), 6)
        temperature = result["canonical_observations"][0]
        self.assertEqual(temperature["observation_kind"], "station_observation")
        self.assertEqual(temperature["quality"]["flag"], "unchecked")
        self.assertEqual(temperature["time_start"], "2026-12-18T20:29:00Z")
        self.assertEqual(temperature["location"]["station_id"], "1490")

    def test_page_without_timestamp_is_not_classified_as_live(self):
        page = "<h1>Estación sin datos</h1><p>Ubicación: San Pedro - Buenos Aires</p>"
        checked = datetime(2026, 12, 20, 12, 0, tzinfo=timezone.utc)
        result = MODULE.parse_station_page(page, {"station_id": 77}, checked)
        self.assertEqual(result["freshness_status"], "unknown")
        self.assertEqual(result["normalization_status"], "page_only_or_partial")

    def test_midnight_interval_rollover(self):
        self.assertEqual(MODULE.estimate_interval_minutes(["23:55", "00:00", "00:05"]), 5)

if __name__ == "__main__":
    unittest.main()
