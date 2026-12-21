import unittest

from lnm.verification import verify_forecasts


def station_record(value, when="2026-12-20T12:00:00Z", flag="provider_quality_controlled"):
    return {
        "record_id": f"obs-{value}-{flag}",
        "source_id": "station_network_a",
        "product_id": "automatic_station",
        "variable": "precipitation",
        "value": value,
        "unit": "mm",
        "observation_kind": "station_observation",
        "time_start": when,
        "time_end": when,
        "retrieved_at": "2026-12-20T13:00:00Z",
        "spatial_support": "station",
        "location": {"station_id": "station-1"},
        "quality": {"flag": flag},
        "provenance": {"source_url": "https://example.test/obs", "retrieval_method": "test fixture"},
    }


def forecast_record(value, lead=24, when="2026-12-20T12:00:00Z"):
    from datetime import datetime, timedelta
    valid = datetime.fromisoformat(when.replace("Z", "+00:00"))
    issued = valid - timedelta(hours=lead)
    issued_text = issued.isoformat().replace("+00:00", "Z")
    return {
        "record_id": f"fc-{value}",
        "source_id": "open_meteo",
        "product_id": "ecmwf_ifs025",
        "model": "ecmwf_ifs025",
        "variable": "precipitation",
        "value": value,
        "unit": "mm",
        "observation_kind": "forecast",
        "issued_at": issued_text,
        "valid_time": when,
        "lead_hours": lead,
        "spatial_support": "station",
        "location": {"station_id": "station-1"},
    }


class ForecastVerificationTests(unittest.TestCase):
    def test_continuous_and_precipitation_scores(self):
        report = verify_forecasts(
            [forecast_record(2), forecast_record(0, when="2026-12-20T13:00:00Z")],
            [station_record(3), station_record(0, when="2026-12-20T13:00:00Z", flag="structural_check_passed")],
        )
        self.assertEqual(report["paired_samples"], 2)
        score = report["scores"][0]
        self.assertAlmostEqual(score["bias"], -0.5)
        self.assertAlmostEqual(score["mae"], 0.5)
        self.assertAlmostEqual(score["rmse"], 2 ** 0.5 / 2)
        self.assertEqual(score["precipitation_event"]["hits"], 1)
        self.assertEqual(score["precipitation_event"]["misses"], 0)
        self.assertEqual(score["precipitation_event"]["false_alarms"], 0)

    def test_reanalysis_is_never_accepted_as_observation(self):
        reanalysis = {**station_record(4), "observation_kind": "reanalysis"}
        report = verify_forecasts([forecast_record(4)], [reanalysis])
        self.assertEqual(report["paired_samples"], 0)
        self.assertEqual(report["eligible_station_observations"], 0)

    def test_suspect_and_rejected_observations_are_excluded(self):
        report = verify_forecasts(
            [forecast_record(2)],
            [station_record(2, flag="suspect"), station_record(2, flag="rejected")],
        )
        self.assertEqual(report["paired_samples"], 0)
        self.assertEqual(report["excluded_observations"], 2)

    def test_no_spatial_interpolation_or_station_mismatch(self):
        observation = station_record(2)
        observation["location"]["station_id"] = "another-station"
        report = verify_forecasts([forecast_record(2)], [observation])
        self.assertEqual(report["paired_samples"], 0)
        self.assertEqual(report["skipped_forecasts"]["no_unique_station_reference"], 1)

    def test_duplicate_reference_is_ambiguous_and_skipped(self):
        report = verify_forecasts(
            [forecast_record(2)],
            [station_record(2), station_record(2)],
        )
        self.assertEqual(report["paired_samples"], 0)
        self.assertEqual(report["skipped_forecasts"]["no_unique_station_reference"], 1)

    def test_timezone_and_valid_time_must_match(self):
        report = verify_forecasts(
            [forecast_record(2)],
            [station_record(2, when="2026-12-20T09:00:00-03:00")],
        )
        self.assertEqual(report["paired_samples"], 1)

    def test_negative_precipitation_threshold_is_rejected(self):
        with self.assertRaises(ValueError):
            verify_forecasts([], [], -1)


if __name__ == "__main__":
    unittest.main()
