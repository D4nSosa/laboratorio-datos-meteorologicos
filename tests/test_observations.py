import unittest

from lnm.observations import validate_observation, validate_observation_catalog


def valid_record(**changes):
    record = {
        "record_id": "smn:station-001:temperature:2026-12-20T12:00:00Z",
        "source_id": "smn",
        "product_id": "surface-observation",
        "variable": "air_temperature",
        "value": 28.4,
        "unit": "Cel",
        "observation_kind": "station_observation",
        "time_start": "2026-12-20T12:00:00Z",
        "time_end": "2026-12-20T12:00:00Z",
        "retrieved_at": "2026-12-20T12:05:00Z",
        "spatial_support": "station",
        "location": {"station_id": "001"},
        "quality": {"flag": "unchecked"},
        "provenance": {"source_url": "https://example.org/data", "retrieval_method": "official API"},
    }
    record.update(changes)
    return record


class ObservationRecordTests(unittest.TestCase):
    def test_valid_station_observation(self):
        self.assertEqual(validate_observation(valid_record()), [])

    def test_null_is_not_silently_treated_as_zero(self):
        record = valid_record(value=None, missing_reason="sensor_unavailable")
        self.assertEqual(validate_observation(record), [])

    def test_null_requires_missing_reason(self):
        self.assertTrue(any("missing_reason" in e for e in validate_observation(valid_record(value=None))))

    def test_boolean_and_infinite_values_are_rejected(self):
        self.assertTrue(validate_observation(valid_record(value=True)))
        self.assertTrue(validate_observation(valid_record(value=float("inf"))))

    def test_station_support_requires_station_id(self):
        errors = validate_observation(valid_record(location={}))
        self.assertTrue(any("station_id" in e for e in errors))

    def test_grid_support_requires_valid_coordinates_and_grid_id(self):
        record = valid_record(
            spatial_support="grid_cell",
            location={"latitude": 120, "longitude": -60},
            observation_kind="reanalysis",
        )
        errors = validate_observation(record)
        self.assertTrue(any("latitude" in e for e in errors))
        self.assertTrue(any("grid_id" in e for e in errors))

    def test_time_range_compares_instants(self):
        errors = validate_observation(valid_record(
            time_end="2026-12-20T12:30:00+01:00"
        ))
        self.assertTrue(any("time_end" in e for e in errors))

    def test_naive_timestamp_is_rejected(self):
        errors = validate_observation(valid_record(time_start="2026-12-20T12:00:00"))
        self.assertTrue(any("zona horaria" in e for e in errors))

    def test_provenance_is_required_and_must_be_descriptive(self):
        self.assertTrue(any("provenance" in e for e in validate_observation(
            {k: v for k, v in valid_record().items() if k != "provenance"}
        )))
        self.assertTrue(any("HTTPS" in e for e in validate_observation(
            valid_record(provenance={"source_url": "http://example.org", "retrieval_method": "API"})
        )))
        self.assertTrue(any("retrieval_method" in e for e in validate_observation(
            valid_record(provenance={"source_url": "https://example.org"})
        )))

    def test_duplicate_record_ids_are_rejected(self):
        record = valid_record()
        errors = validate_observation_catalog({"records": [record, record]})
        self.assertTrue(any("duplicado" in e for e in errors))

    def test_malformed_catalogue_does_not_crash(self):
        self.assertTrue(validate_observation_catalog({"records": [None, {"record_id": []}]}))


if __name__ == "__main__":
    unittest.main()
