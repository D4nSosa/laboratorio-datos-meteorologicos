import unittest

from lnm.diagnostics import evaluate_evidence


CATALOG = {"groups": [{"phenomena": [{
    "id": "hail", "evidence": ["ground_report", "hail_pad"],
    "caution": "Un reporte requiere revisión.",
}]}]}


class EvidenceScreeningTests(unittest.TestCase):
    def test_registered_evidence_is_only_screened_for_review(self):
        result = evaluate_evidence(CATALOG, "hail", [{
            "type": "ground_report", "source": "field report",
            "observed_at": "2026-12-20T10:00:00Z",
        }])
        self.assertEqual(result["screening_status"], "evidence_available_for_review")
        self.assertFalse(result["automatic_confirmation"])
        self.assertTrue(result["review_required"])

    def test_cape_like_unregistered_evidence_cannot_confirm_hail(self):
        result = evaluate_evidence(CATALOG, "hail", [{"type": "cape"}])
        self.assertEqual(result["screening_status"], "insufficient_evidence")
        self.assertFalse(result["automatic_confirmation"])

    def test_unknown_phenomenon_is_not_assessed(self):
        result = evaluate_evidence(CATALOG, "unknown", [])
        self.assertEqual(result["screening_status"], "unknown_phenomenon")


if __name__ == "__main__":
    unittest.main()
