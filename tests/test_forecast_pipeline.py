import json
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
import importlib.util

ROOT = Path(__file__).resolve().parents[1]


def load_module(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


ARCHIVER = load_module("archivar_pronosticos_referencia", ROOT / "scripts/archivar_pronosticos_referencia.py")
EVALUATOR = load_module("evaluar_pronosticos_archivados", ROOT / "scripts/evaluar_pronosticos_archivados.py")


class ForecastPipelineTests(unittest.TestCase):
    def test_archiver_runs_each_location_model_pair_and_deduplicates(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            config = root / "config.json"
            archive = root / "archive.json"
            config.write_text(json.dumps({
                "models": ["ecmwf_ifs025", "icon_seamless"],
                "locations": [
                    {"location_id": "grid", "location_kind": "point", "latitude": -28.5, "longitude": -57.1},
                    {"location_id": "S-1", "location_kind": "station", "station_id": "S-1", "latitude": -27.5, "longitude": -56.5},
                ],
            }), encoding="utf-8")

            def fake_run(command, **kwargs):
                output = Path(command[command.index("--output") + 1])
                model = command[command.index("--model") + 1]
                location = command[command.index("--location-id") + 1] if "--location-id" in command else command[command.index("--station-id") + 1]
                output.write_text(json.dumps({
                    "retrieved_at": "2026-12-21T06:00:00Z",
                    "records": [{"record_id": f"{location}:{model}", "model": model,
                                 "location": {"reference_point_id": location}}],
                }), encoding="utf-8")
                return SimpleNamespace(returncode=0, stdout="ok", stderr="")

            with patch.object(ARCHIVER.subprocess, "run", side_effect=fake_run) as mocked:
                result = ARCHIVER.archive(config, archive)
            self.assertEqual(mocked.call_count, 4)
            self.assertEqual(result["record_count"], 4)
            self.assertEqual(len(result["latest_run_batch"]["successful_queries"]), 4)

    def test_evaluator_reports_missing_pairs_without_fabricating_scores(self):
        with tempfile.TemporaryDirectory() as tmp:
            archive = Path(tmp) / "archive.json"
            output = Path(tmp) / "verification.json"
            archive.write_text(json.dumps({"records": [{
                "observation_kind": "forecast", "variable": "precipitation",
                "value": 2.0, "unit": "mm", "valid_time": "2026-12-20T12:00:00Z",
                "lead_hours": 24, "model": "ecmwf_ifs025",
                "location": {"verification_station_id": "NO-MATCH"},
            }]}), encoding="utf-8")
            report = EVALUATOR.evaluate(archive, output)
            self.assertEqual(report["status"], "awaiting_quality_controlled_station_pairs")
            self.assertEqual(report["paired_samples"], 0)
            self.assertEqual(report["scores"], [])
            self.assertTrue(output.exists())


if __name__ == "__main__":
    unittest.main()
