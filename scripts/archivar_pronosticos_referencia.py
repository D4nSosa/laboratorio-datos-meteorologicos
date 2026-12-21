#!/usr/bin/env python3
"""Archive multimodel Previous Runs at documented national reference locations."""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CONFIG = ROOT / "research/forecast/reference-points.json"
ARCHIVE = ROOT / "research/forecast/archive.json"
DOWNLOADER = ROOT / "scripts/descargar_pronosticos_historicos.py"


def archive(config_path: Path = CONFIG, archive_path: Path = ARCHIVE) -> dict:
    config = json.loads(config_path.read_text(encoding="utf-8"))
    existing = json.loads(archive_path.read_text(encoding="utf-8")) if archive_path.exists() else {}
    by_id = {row["record_id"]: row for row in existing.get("records", []) if isinstance(row, dict) and row.get("record_id")}
    runs = []
    errors = []
    with tempfile.TemporaryDirectory(prefix="lnm-forecast-") as temp:
        for location in config.get("locations", []):
            for model in config.get("models", []):
                output = Path(temp) / f"{location['location_id']}-{model}.json"
                command = [
                    sys.executable, str(DOWNLOADER),
                    "--location-kind", location["location_kind"],
                    "--latitude", str(location["latitude"]),
                    "--longitude", str(location["longitude"]),
                    "--model", model,
                    "--output", str(output),
                ]
                if location["location_kind"] == "station":
                    command.extend(["--station-id", str(location["station_id"])])
                else:
                    command.extend(["--location-id", str(location["location_id"])])
                result = subprocess.run(command, cwd=ROOT, capture_output=True, text=True, timeout=90)
                if result.returncode != 0:
                    errors.append({"location_id": location["location_id"], "model": model,
                                   "error": (result.stderr or result.stdout)[-1200:]})
                    continue
                payload = json.loads(output.read_text(encoding="utf-8"))
                new_rows = payload.get("records", [])
                for row in new_rows:
                    prior = by_id.get(row["record_id"])
                    if prior is None or row.get("provenance", {}).get("retrieved_at", "") > prior.get("provenance", {}).get("retrieved_at", ""):
                        by_id[row["record_id"]] = row
                runs.append({
                    "location_id": location["location_id"], "location_kind": location["location_kind"],
                    "model": model, "retrieved_at": payload.get("retrieved_at"),
                    "record_count": len(new_rows), "status": "success",
                })
    if not runs and errors:
        raise RuntimeError("Fallaron todas las consultas de pronósticos: " + json.dumps(errors, ensure_ascii=False))
    records = sorted(by_id.values(), key=lambda row: (
        row.get("location", {}).get("reference_point_id", row.get("location", {}).get("verification_station_id", "")),
        row.get("model", ""), row.get("valid_time", ""), row.get("lead_hours", 0), row.get("variable", "")
    ))
    now = datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")
    report = {
        "schema_version": "1.0.0",
        "dataset": "Open-Meteo Previous Runs · fixed-lead archive",
        "updated_at_utc": now,
        "locations": config.get("locations", []),
        "models": config.get("models", []),
        "record_count": len(records),
        "records": records,
        "latest_run_batch": {"retrieved_at_utc": now, "successful_queries": runs, "failed_queries": errors},
        "interpretation": [
            "Los valores son pronósticos de modelos archivados, no observaciones.",
            "La API Previous Runs entrega offsets fijos de 1 a 7 días; no se declara la hora exacta de inicialización.",
            "El punto territorial de Virasoro no es una estación y no se usa como referencia de verificación.",
            "La estación SIGA A872971 se conserva como identidad de referencia; la verificación requiere observaciones independientes con el mismo identificador, variable, instante y unidad.",
        ],
    }
    archive_path.parent.mkdir(parents=True, exist_ok=True)
    archive_path.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return report


def main() -> int:
    parser = argparse.ArgumentParser(description="Archiva pronósticos multimodelo en puntos nacionales de referencia.")
    parser.add_argument("--config", type=Path, default=CONFIG)
    parser.add_argument("--output", type=Path, default=ARCHIVE)
    args = parser.parse_args()
    try:
        report = archive(args.config, args.output)
    except (OSError, ValueError, TypeError, RuntimeError, subprocess.SubprocessError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2
    print(json.dumps({"record_count": report["record_count"], "successful_queries": len(report["latest_run_batch"]["successful_queries"]), "failed_queries": len(report["latest_run_batch"]["failed_queries"])}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
