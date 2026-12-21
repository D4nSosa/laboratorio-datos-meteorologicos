import importlib.util
import json
import unittest
from datetime import datetime, timezone
from pathlib import Path

MODULE_PATH = Path(__file__).resolve().parents[1] / "scripts" / "actualizar_catalogo_siga.py"
SPEC = importlib.util.spec_from_file_location("actualizar_catalogo_siga", MODULE_PATH)
MODULE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)

class SIGACatalogTests(unittest.TestCase):
    def test_extracts_catalog_endpoint_from_public_discovery_script(self):
        script = "var URL_MYSQL_ESTACION = 'document/estaciones/listado.php';"
        self.assertEqual(
            MODULE.extract_catalog_url(script),
            "https://siga.inta.gob.ar/document/estaciones/listado.php"
        )

    def test_rejects_external_catalog_host(self):
        with self.assertRaises(ValueError):
            MODULE.extract_catalog_url("var URL_MYSQL_ESTACION = 'https://example.com/stations.json';")

    def test_normalizes_station_metadata_without_claiming_realtime(self):
        station = MODULE.normalize_station({
            "idInterno": 91008, "nombre": "Maria Grande 2da.", "tipo": "Omixom",
            "localidad": "Parana", "provincia": "Entre Rios", "latitud": -31.69,
            "longitud": -59.65, "altura": 0, "minimoDiario": "2017-05-23",
            "maximoDiario": "2017-10-25"
        })
        self.assertEqual(station["network_id"], "inta_siga")
        self.assertEqual(station["province"], "Entre Rios")
        self.assertEqual(station["near_real_time_status"], "not_verified")
        self.assertEqual(station["series_end_date"], "2017-10-25")

    def test_build_catalog(self):
        script = "var URL_MYSQL_ESTACION = 'document/estaciones/listado.php';"
        payload = json.dumps([{"idInterno": 1, "nombre": "Estación", "provincia": "Corrientes", "latitud": -28.5, "longitud": -57.1}]).encode()
        result = MODULE.build_catalog(script, payload, datetime(2026, 12, 20, tzinfo=timezone.utc))
        self.assertEqual(result["station_count"], 1)
        self.assertEqual(result["stations"][0]["network_id"], "inta_siga")

if __name__ == "__main__":
    unittest.main()
