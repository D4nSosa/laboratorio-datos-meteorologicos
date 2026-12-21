#!/usr/bin/env python3
"""Evaluate archived numerical forecasts against eligible independent station data."""
from __future__ import annotations

import json
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from lnm.verification import verify_forecasts  # noqa: E402


def evaluate(archive_path: Path, output_path: Path) -> dict:
    archive = json.loads(archive_path.read_text(encoding="utf-8"))
    canonical_path = ROOT / "research/observations/catalog.json"
    canonical = json.loads(canonical_path.read_text(encoding="utf-8")) if canonical_path.exists() else {"records": []}
    live_path = ROOT / "docs/datos/agroclima/observaciones-recientes.json"
    live = json.loads(live_path.read_text(encoding="utf-8")) if live_path.exists() else {"records": []}
    smn_path = ROOT / "docs/datos/smn/observaciones-recientes.json"
    smn = json.loads(smn_path.read_text(encoding="utf-8")) if smn_path.exists() else {"records": []}
    observations = list(canonical.get("records", [])) + list(live.get("records", [])) + list(smn.get("records", []))
    result = verify_forecasts(archive.get("records", []), observations)
    report = {
        **result,
        "evaluated_at_utc": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
        "status": "scores_available" if result["paired_samples"] else "awaiting_quality_controlled_station_pairs",
        "observation_catalogs": {
            "canonical_research_records": len(canonical.get("records", [])),
            "latest_agroclima_records": len(live.get("records", [])),
            "latest_smn_records": len(smn.get("records", [])),
        },
        "message": (
            "Hay pares elegibles; consultar métricas por modelo, variable y anticipación."
            if result["paired_samples"]
            else "No hay pares únicos de observación de estación con calidad aceptada, mismo identificador, variable, instante válido y unidad. No se publican métricas ni se reemplaza la referencia por satélite o reanálisis."
        ),
    }
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return report


if __name__ == "__main__":
    try:
        result = evaluate(ROOT / "research/forecast/archive.json", ROOT / "research/forecast/verification.json")
    except (OSError, ValueError, TypeError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        raise SystemExit(2)
    print(json.dumps({"status": result["status"], "paired_samples": result["paired_samples"], "scores": len(result["scores"])}, ensure_ascii=False))
