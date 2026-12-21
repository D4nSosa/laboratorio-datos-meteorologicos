import unittest
from datetime import datetime, timezone

from lnm.coverage import build_coverage_snapshot


class NationalCoverageTests(unittest.TestCase):
    def test_inventory_counts_are_not_reported_as_live_station_counts(self):
        result = build_coverage_snapshot(
            {"network_records": [{"network_id": "agroclima", "name": "AgroClima",
                                  "integration_status": "catalogued",
                                  "live_station_health": "not_verified"}]},
            {"stations": [{"station_id": 1, "latitude": -28.0, "longitude": -57.0}]},
            {"stations": [{"station_id": 1, "page_reachable": True,
                           "freshness_status": "fresh", "province_text": "Corrientes"}]},
            {"status": "pending", "stations": []},
            datetime(2026, 12, 21, tzinfo=timezone.utc),
        )
        agro = result["networks"][0]
        self.assertEqual(agro["inventory_station_count"], 1)
        self.assertEqual(agro["page_reachable_in_last_audit"], 1)
        self.assertEqual(agro["live_station_health"], "not_verified")
        self.assertEqual(result["variable_coverage"], "not_assessed")
        self.assertEqual(result["province_inventory_counts"][0]["province"], "Corrientes")

    def test_missing_province_is_not_interpreted_as_no_station(self):
        result = build_coverage_snapshot({}, {"stations": [{"station_id": 2}]},
                                         {"stations": []}, {"stations": []})
        self.assertEqual(result["province_inventory_counts"], [])
        self.assertIn("metadatos incompletos", result["interpretation"][2])


if __name__ == "__main__":
    unittest.main()
