import importlib.util
import unittest
from pathlib import Path

MODULE_PATH = Path(__file__).resolve().parents[1] / "scripts" / "actualizar_alertas_smn.py"
SPEC = importlib.util.spec_from_file_location("actualizar_alertas_smn", MODULE_PATH)
MODULE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)

CAP = b"""<?xml version="1.0" encoding="UTF-8"?>
<alert xmlns="urn:oasis:names:tc:emergency:cap:1.2">
  <identifier>urn:test:001</identifier><sender>smn@example.test</sender>
  <sent>2026-12-20T10:00:00-03:00</sent><status>Actual</status><msgType>Alert</msgType><scope>Public</scope>
  <info><event>Tormentas</event><headline>Tormentas fuertes</headline><severity>Severe</severity>
    <urgency>Immediate</urgency><certainty>Likely</certainty>
    <onset>2026-12-20T11:00:00-03:00</onset><expires>2026-12-20T15:00:00-03:00</expires>
    <description>Tormentas con rafagas.</description><instruction>Seguir indicaciones oficiales.</instruction>
    <area><areaDesc>Corrientes</areaDesc><polygon>-28.0,-56.0 -27.0,-56.0 -27.0,-55.0</polygon></area>
  </info>
</alert>"""

class SmnCapIngestionTests(unittest.TestCase):
    def test_parse_cap_preserves_official_fields_and_area(self):
        record = MODULE.parse_cap(CAP, "https://example.test/cap.xml", "alertas", "2026-12-20T13:00:00Z")
        flat = MODULE.flatten(record)
        self.assertEqual(record["identifier"], "urn:test:001")
        self.assertEqual(flat["headline"], "Tormentas fuertes")
        self.assertEqual(flat["severity"], "Severe")
        self.assertEqual(flat["area_descriptions"], ["Corrientes"])
        self.assertEqual(len(flat["areas"][0]["polygon"]), 1)
        self.assertEqual(len(record["content_hash"]), 64)
        later = MODULE.parse_cap(CAP, "https://example.test/cap.xml", "alertas", "2026-12-20T13:15:00Z")
        self.assertEqual(record["content_hash"], later["content_hash"])

    def test_rss_parser_reads_cap_links(self):
        rss = b"""<rss version="2.0"><channel><item><title>Tormentas</title><link>https://example.test/cap.xml</link></item></channel></rss>"""
        self.assertEqual(MODULE.rss_items(rss, "https://example.test/feed.xml"), [("Tormentas", "https://example.test/cap.xml")])


    def test_rss_parser_resolves_relative_cap_links(self):
        rss = b"""<rss version="2.0"><channel><item><title>Tormentas</title><link>/CAP/alerta.xml</link></item></channel></rss>"""
        self.assertEqual(
            MODULE.rss_items(rss, "https://ssl.smn.gob.ar/feeds/alertas.xml"),
            [("Tormentas", "https://ssl.smn.gob.ar/CAP/alerta.xml")],
        )

    def test_update_and_cancel_references_supersede_previous_alerts(self):
        alert = {"sender": "smn", "identifier": "alert-1", "sent": "2026-12-20T10:00:00Z", "message_type": "Alert"}
        update = {"sender": "smn", "identifier": "update-1", "sent": "2026-12-20T11:00:00Z", "message_type": "Update", "references": "smn,alert-1,2026-12-20T10:00:00Z"}
        cancel = {"sender": "smn", "identifier": "cancel-1", "sent": "2026-12-20T12:00:00Z", "message_type": "Cancel", "references": "smn,update-1,2026-12-20T11:00:00Z"}
        self.assertEqual(
            MODULE.referenced_messages([alert, update, cancel]),
            {("smn", "alert-1", "2026-12-20T10:00:00Z"), ("smn", "update-1", "2026-12-20T11:00:00Z")},
        )


    def test_official_smn_index_extracts_xml_cap_documents(self):
        page = b"""<html><body><h3>Tormentas fuertes</h3><a href="/feeds/CAP/alerta.xml">Ver XML CAP</a></body></html>"""
        self.assertEqual(
            MODULE.cap_index_items(page, "https://ssl.smn.gob.ar/CAP/AR.php"),
            [("Ver XML CAP", "https://ssl.smn.gob.ar/feeds/CAP/alerta.xml")],
        )

    def test_time_parser_normalizes_offsets(self):
        parsed = MODULE.parse_time("2026-12-20T10:00:00-03:00")
        self.assertEqual(parsed.isoformat(), "2026-12-20T13:00:00+00:00")

    def test_time_parser_rejects_timezone_naive_values(self):
        self.assertIsNone(MODULE.parse_time("2026-12-20T10:00:00"))
        self.assertIsNone(MODULE.parse_time("not-a-timestamp"))

if __name__ == "__main__":
    unittest.main()
