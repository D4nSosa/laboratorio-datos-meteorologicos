import importlib.util
import unittest
from pathlib import Path
SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "descargar_pronosticos_historicos.py"
SPEC = importlib.util.spec_from_file_location("descargar_pronosticos_historicos", SCRIPT)
MODULE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)

class PreviousRunsArchiveTests(unittest.TestCase):
    def test_records_keep_fixed_lead_units_and_point_location(self):
        payload = {"hourly": {"time": ["2026-12-20T12:00", "2026-12-20T13:00"],
            "temperature_2m_previous_day1": [24.5, None],
            "precipitation_previous_day1": [1.2, 0.0],
            "wind_speed_10m_previous_day1": [12.0, 14.0]},
            "hourly_units": {"temperature_2m_previous_day1": "°C",
            "precipitation_previous_day1": "mm", "wind_speed_10m_previous_day1": "km/h"}}
        rows = MODULE.build_records(payload, "ST-01", -28.05, -56.02, "ecmwf_ifs025", "2026-12-21T10:00:00Z")
        self.assertEqual(len(rows), 5)
        temp = next(row for row in rows if row["variable"] == "temperature_2m")
        self.assertEqual(temp["lead_hours"], 24)
        self.assertEqual(temp["model"], "ecmwf_ifs025")
        self.assertEqual(temp["location"]["verification_station_id"], "ST-01")
        self.assertEqual(temp["spatial_support"], "point")
        self.assertEqual(temp["unit"], "°C")
        self.assertTrue(temp["valid_time"].endswith("Z"))

    def test_reference_grid_point_is_not_marked_as_a_station(self):
        payload = {"hourly": {"time": ["2026-12-20T12:00"], "precipitation_previous_day1": [2.0]}}
        rows = MODULE.build_records(payload, "virasoro-reference", -28.536, -57.1732,
                                    "ecmwf_ifs025", "2026-12-21T10:00:00Z",
                                    location_kind="point", location_id="virasoro-reference")
        self.assertEqual(rows[0]["location"]["reference_point_id"], "virasoro-reference")
        self.assertNotIn("verification_station_id", rows[0]["location"])

    def test_invalid_timestamp_is_skipped_and_utc_wall_time_is_parsed_as_utc(self):
        payload = {"hourly": {"time": ["not-a-time", "2026-12-20T12:00"], "precipitation_previous_day1": [1, 2]}}
        rows = MODULE.build_records(payload, "ST-01", -28, -56, "ecmwf_ifs025", "2026-12-21T10:00:00Z")
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["value"], 2)

if __name__ == "__main__":
    unittest.main()
