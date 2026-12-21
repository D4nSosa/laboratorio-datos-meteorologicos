import tempfile
import unittest
from pathlib import Path

from lnm.historical_sources import (
    build_archived_historical_catalog, load_corrientes_daily, load_era5_annual
)


class HistoricalSourceAdapterTests(unittest.TestCase):
    def test_corrientes_daily_is_regional_not_station(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "rain.csv"
            path.write_text(
                "date,department,rainfall_mm,latitude,longitude\n"
                "2026-10-01,Virasoro,12.5,-28.5,-56.0\n"
                "2026-10-02,Ituzaingo,, -27.5,-56.5\n"
                "2026-10-03,Santo Tome,-1,-28.5,-56.0\n",
                encoding="utf-8",
            )
            rows = load_corrientes_daily(path)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["observation_kind"], "derived")
        self.assertEqual(rows[0]["spatial_support"], "region")
        self.assertEqual(rows[0]["unit"], "mm")
        self.assertNotIn("station_id", rows[0]["location"])
        self.assertEqual(rows[0]["time_start"], "2026-10-01T03:00:00Z")

    def test_repository_historical_catalog_loads_real_archived_sources(self):
        root = Path(__file__).resolve().parents[1]
        catalog = build_archived_historical_catalog(root)
        sources = {row["source_id"] for row in catalog["records"]}
        self.assertIn("corrientes_production", sources)
        self.assertIn("era5", sources)
        self.assertGreaterEqual(catalog["record_count"], 5000)
        self.assertTrue(all(row["quality"]["flag"] == "unchecked" for row in catalog["records"]
                            if row["source_id"] == "corrientes_production"))

    def test_era5_is_grid_reanalysis(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            csv_path = root / "annual.csv"
            meta_path = root / "meta.json"
            csv_path.write_text("anio,precipitacion_anual_mm\n2024,1900.5\n", encoding="utf-8")
            meta_path.write_text(
                '{"coordenadas_celda_devuelta":{"latitud":-28.0,"longitud":-56.0},'
                '"fecha_consulta_utc":"2026-10-28T19:56:18.273953+00:00",'
                '"api_url":"https://archive-api.open-meteo.com/v1/archive"}',
                encoding="utf-8",
            )
            rows = load_era5_annual(csv_path, meta_path)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["observation_kind"], "reanalysis")
        self.assertEqual(rows[0]["spatial_support"], "point")
        self.assertEqual(rows[0]["location"]["grid_id"], "era5:-28.0:-56.0")


if __name__ == "__main__":
    unittest.main()
