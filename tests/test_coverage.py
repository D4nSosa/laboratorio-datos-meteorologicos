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

    def test_variable_coverage_uses_records_not_station_inventory(self):
        observations = {"records": [{
            "record_id": "station-a-rain-1", "source_id": "station_network",
            "product_id": "automatic_station", "variable": "precipitation",
            "value": 4.2, "unit": "mm", "observation_kind": "station_observation",
            "time_start": "2026-12-20T12:00:00Z", "time_end": "2026-12-20T12:00:00Z",
            "retrieved_at": "2026-12-20T12:05:00Z", "spatial_support": "station",
            "location": {"station_id": "station-a"},
            "quality": {"flag": "provider_quality_controlled"},
            "provenance": {"source_url": "https://example.org/data", "retrieval_method": "official API"},
        }]}
        result = build_coverage_snapshot(
            {"network_records": []}, {"stations": [{"station_id": "inventory-only"}]},
            {"stations": []}, {"stations": []},
            datetime(2026, 12, 21, tzinfo=timezone.utc), observations,
        )
        coverage = result["variable_coverage"]
        self.assertEqual(coverage["status"], "assessed")
        self.assertEqual(coverage["variables"][0]["variable"], "precipitation")
        self.assertEqual(coverage["variables"][0]["station_reference_eligible_station_count"], 1)
        self.assertEqual(coverage["variables"][0]["record_count"], 1)

    def test_unchecked_station_data_is_visible_but_not_verification_eligible(self):
        observations = {"records": [{
            "record_id": "station-a-temp-1", "source_id": "station_network",
            "product_id": "automatic_station", "variable": "air_temperature",
            "value": 25.0, "unit": "Cel", "observation_kind": "station_observation",
            "time_start": "2026-12-20T12:00:00Z", "time_end": "2026-12-20T12:00:00Z",
            "retrieved_at": "2026-12-20T12:05:00Z", "spatial_support": "station",
            "location": {"station_id": "station-a"},
            "quality": {"flag": "unchecked"},
            "provenance": {"source_url": "https://example.org/data", "retrieval_method": "official API"},
        }]}
        result = build_coverage_snapshot({}, {}, {}, {}, observation_catalog=observations)
        variable = result["variable_coverage"]["variables"][0]
        self.assertEqual(variable["record_count"], 1)
        self.assertEqual(variable["station_reference_eligible_record_count"], 0)


if __name__ == "__main__":
    unittest.main()
