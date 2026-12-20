import unittest
from lnm.catalog import validate_event_catalog, validate_phenomenon_catalog

VALID_PHENOMENA = {"schema_version":"1.0.0","groups":[{"id":"precipitation","phenomena":[{"id":"hail","label":"Granizo","variables":["hail_size"],"evidence":["ground_report","hail_pad"]}]}],"variable_definitions":[{"id":"hail_size","unit":"mm"}]}

class PhenomenonCatalogueTests(unittest.TestCase):
    def test_national_phenomenon_catalogue_validates(self):
        self.assertEqual(validate_phenomenon_catalog(VALID_PHENOMENA), [])
    def test_duplicate_phenomenon_ids_are_rejected(self):
        broken={**VALID_PHENOMENA,"groups":[*VALID_PHENOMENA["groups"],{"id":"other","phenomena":[{"id":"hail","label":"Duplicate","variables":["hail_size"],"evidence":["ground_report"]}]}]}
        self.assertTrue(any("único" in error for error in validate_phenomenon_catalog(broken)))
    def test_event_must_use_registered_phenomenon(self):
        event={"events":[{"event_id":"test-1","phenomenon":"unknown","start_time":"2026-12-20T10:00:00Z","end_time":None,"region":{"description":"Argentina"},"status":"candidate","evidence":[{"type":"ground_report","source":"test","observed_at":"2026-12-20T10:00:00Z"}]}]}
        self.assertTrue(any("no existe" in error for error in validate_event_catalog(event,VALID_PHENOMENA)))

if __name__ == "__main__":
    unittest.main()
