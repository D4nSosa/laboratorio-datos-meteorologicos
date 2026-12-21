import unittest

from lnm.catalog import (
    phenomenon_ids,
    validate_event_catalog,
    validate_phenomenon_catalog,
)

VALID_PHENOMENA = {
    "schema_version": "1.0.0",
    "groups": [{
        "id": "precipitation",
        "phenomena": [{
            "id": "hail",
            "label": "Granizo",
            "variables": ["hail_size"],
            "evidence": ["ground_report", "hail_pad"],
        }],
    }],
    "variable_definitions": [{"id": "hail_size", "unit": "mm"}],
}


def make_event(**overrides):
    event = {
        "event_id": "test-1",
        "phenomenon": "hail",
        "start_time": "2026-12-20T10:00:00Z",
        "end_time": None,
        "region": {"description": "Argentina"},
        "status": "candidate",
        "evidence": [{
            "type": "ground_report",
            "source": "test",
            "observed_at": "2026-12-20T10:00:00Z",
        }],
    }
    event.update(overrides)
    return {"events": [event]}


class PhenomenonCatalogueTests(unittest.TestCase):
    def test_national_phenomenon_catalogue_validates(self):
        self.assertEqual(validate_phenomenon_catalog(VALID_PHENOMENA), [])

    def test_duplicate_phenomenon_ids_are_rejected(self):
        broken = {
            **VALID_PHENOMENA,
            "groups": [
                *VALID_PHENOMENA["groups"],
                {
                    "id": "other",
                    "phenomena": [{
                        "id": "hail",
                        "label": "Duplicate",
                        "variables": ["hail_size"],
                        "evidence": ["ground_report"],
                    }],
                },
            ],
        }
        self.assertTrue(any("único" in error for error in validate_phenomenon_catalog(broken)))

    def test_malformed_ids_do_not_crash_catalogue_validation(self):
        broken = {
            "schema_version": "1.0.0",
            "groups": [
                {"id": [], "phenomena": [{"id": {}, "label": "X", "variables": ["v"], "evidence": ["e"]}]},
                {"id": "valid", "phenomena": "not-a-list"},
            ],
            "variable_definitions": [None, {"id": []}],
        }
        self.assertTrue(validate_phenomenon_catalog(broken))
        self.assertEqual(phenomenon_ids(broken), set())

    def test_non_list_nested_collections_are_ignored_safely(self):
        self.assertEqual(phenomenon_ids({"groups": [{"phenomena": None}, None]}), set())

    def test_event_must_use_registered_phenomenon(self):
        errors = validate_event_catalog(make_event(phenomenon="unknown"), VALID_PHENOMENA)
        self.assertTrue(any("no existe" in error for error in errors))

    def test_event_timestamps_are_compared_as_instants(self):
        # 10:30 at UTC+01:00 is 09:30 UTC, before the 10:00 UTC start.
        errors = validate_event_catalog(
            make_event(end_time="2026-12-20T10:30:00+01:00"),
            VALID_PHENOMENA,
        )
        self.assertTrue(any("no puede preceder" in error for error in errors))

    def test_event_timestamps_must_include_timezone(self):
        errors = validate_event_catalog(
            make_event(start_time="2026-12-20T10:00:00"),
            VALID_PHENOMENA,
        )
        self.assertTrue(any("zona horaria" in error for error in errors))

    def test_malformed_event_fields_do_not_crash_validation(self):
        errors = validate_event_catalog(
            make_event(event_id=[], phenomenon={}, status=[]),
            VALID_PHENOMENA,
        )
        self.assertTrue(errors)

    def test_event_evidence_requires_traceable_timestamp(self):
        errors = validate_event_catalog(
            make_event(evidence=[{"type": "report", "source": "test", "observed_at": "yesterday"}]),
            VALID_PHENOMENA,
        )
        self.assertTrue(any("observed_at" in error for error in errors))


if __name__ == "__main__":
    unittest.main()
