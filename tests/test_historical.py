import unittest

from lnm.historical import query_historical_series


def record(record_id, time, value, *, kind="station_observation", station="VNA-001", unit="mm", quality="provider_quality_controlled"):
    return {
        "record_id": record_id, "source_id": "verified-network", "product_id": "surface",
        "variable": "precipitation", "value": value, "unit": unit,
        "observation_kind": kind, "time_start": time, "time_end": time,
        "retrieved_at": "2026-12-20T13:00:00Z", "spatial_support": "point" if kind == "satellite_estimate" else "station",
        "location": {"latitude": -28.5, "longitude": -57.1} if kind == "satellite_estimate" else {"station_id": station}, "quality": {"flag": quality},
        "provenance": {"source_url": "https://example.org/observations", "retrieval_method": "provider API"},
    }


class HistoricalSeriesTests(unittest.TestCase):
    def setUp(self):
        self.catalog = {"records": [
            record("b", "2026-12-20T12:00:00Z", 3.2),
            record("a", "2026-12-20T11:00:00-01:00", 1.0),
            record("c", "2026-12-20T12:30:00Z", 0.8, kind="satellite_estimate", station=""),
            record("d", "2026-12-20T13:00:00Z", 99, station="OTHER"),
            record("e", "2026-12-20T12:00:00Z", 1, quality="unchecked"),
        ]}

    def test_filters_station_and_orders_records_without_merging(self):
        result = query_historical_series(
            self.catalog, variable="precipitation",
            start="2026-12-20T10:00:00Z", end="2026-12-20T13:00:00Z",
            station_id="VNA-001",
        )
        self.assertEqual(result["record_count"], 3)
        self.assertEqual([row["record_id"] for row in result["records"]], ["a", "b", "e"])
        self.assertEqual(result["quality_flag_counts"]["unchecked"], 1)

    def test_keeps_observation_types_separate(self):
        result = query_historical_series(
            self.catalog, variable="precipitation",
            start="2026-12-20T10:00:00Z", end="2026-12-20T13:00:00Z",
        )
        self.assertEqual(result["observation_kind_counts"]["station_observation"], 4)
        self.assertEqual(result["observation_kind_counts"]["satellite_estimate"], 1)

    def test_does_not_return_invalid_records(self):
        catalog = {"records": self.catalog["records"] + [{"record_id": "bad"}]}
        result = query_historical_series(
            catalog, variable="precipitation",
            start="2026-12-20T10:00:00Z", end="2026-12-20T13:00:00Z",
        )
        self.assertEqual(result["excluded_invalid_record_count"], 1)

    def test_rejects_naive_or_reversed_intervals(self):
        with self.assertRaises(ValueError):
            query_historical_series(self.catalog, variable="precipitation",
                                    start="2026-12-20T10:00:00", end="2026-12-20T13:00:00Z")
        with self.assertRaises(ValueError):
            query_historical_series(self.catalog, variable="precipitation",
                                    start="2026-12-21T10:00:00Z", end="2026-12-20T13:00:00Z")

    def test_source_and_kind_filters_keep_evidence_separate(self):
        result = query_historical_series(
            self.catalog, variable="precipitation",
            start="2026-12-20T10:00:00Z", end="2026-12-20T13:00:00Z",
            observation_kinds={"satellite_estimate"}, source_ids={"verified-network"},
        )
        self.assertEqual(result["record_count"], 1)
        self.assertEqual(result["records"][0]["observation_kind"], "satellite_estimate")

    def test_empty_result_is_explicit_not_zero_precipitation(self):
        result = query_historical_series(
            self.catalog, variable="relative_humidity",
            start="2026-12-20T10:00:00Z", end="2026-12-20T13:00:00Z",
        )
        self.assertEqual(result["status"], "no_matching_records")
        self.assertEqual(result["record_count"], 0)
        self.assertEqual(result["records"], [])


if __name__ == "__main__":
    unittest.main()
