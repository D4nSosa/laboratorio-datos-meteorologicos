"""Adapters from archived project datasets into canonical historical records.

Only datasets with explicit units and documented temporal/spatial semantics are
adapted. The Corrientes daily table is retained as a regional reported product,
not misrepresented as a point station measurement. ERA5 remains reanalysis.
"""
from __future__ import annotations

import csv
import json
import re
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from typing import Any

from .observations import validate_observation

CORRIENTES_URL = "https://github.com/deaeconomiactes/Precipitaciones-Lluvias"
ERA5_URL = "https://archive-api.open-meteo.com/v1/archive"


def _num(value: Any) -> float | None:
    if value is None or str(value).strip() == "":
        return None
    try:
        number = float(str(value).strip().replace(",", "."))
    except (TypeError, ValueError):
        return None
    return number if number == number and abs(number) != float("inf") else None


def _slug(value: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", value.lower()).strip("-")


def _record(**fields: Any) -> dict:
    record = {
        "quality": {"flag": "unchecked", "notes": "Archivo histórico estructuralmente adaptado; no equivale a validación meteorológica independiente."},
        **fields,
    }
    errors = validate_observation(record)
    if errors:
        raise ValueError("Registro canónico inválido: " + "; ".join(errors))
    return record


def load_corrientes_daily(path: Path) -> list[dict]:
    """Load daily rainfall as regional source records, never as station gauges."""
    rows: list[dict] = []
    with path.open("r", encoding="utf-8-sig", newline="") as handle:
        for row_number, row in enumerate(csv.DictReader(handle), start=1):
            department = (row.get("department") or "").strip()
            day_text = (row.get("date") or "").strip()
            value = _num(row.get("rainfall_mm"))
            if not department or value is None or value < 0:
                continue
            try:
                day = date.fromisoformat(day_text)
            except ValueError:
                continue
            # The source reports daily totals; use an explicit local-day window (UTC-03).
            start = datetime(day.year, day.month, day.day, 3, tzinfo=timezone.utc)
            end = start + timedelta(days=1) - timedelta(seconds=1)
            rows.append(_record(
                record_id=f"corrientes-daily:{_slug(department)}:{day.isoformat()}:{row_number}",
                source_id="corrientes_production",
                product_id="department-daily-rainfall",
                variable="precipitation",
                value=value,
                unit="mm",
                observation_kind="derived",
                time_start=start.isoformat().replace("+00:00", "Z"),
                time_end=end.isoformat().replace("+00:00", "Z"),
                retrieved_at="2026-10-29T00:00:00Z",
                spatial_support="region",
                location={"geometry_ref": f"corrientes-department:{_slug(department)}", "region_name": department},
                provenance={"source_url": CORRIENTES_URL, "retrieval_method": "archived provincial daily rainfall CSV; regional reported record"},
            ))
    return rows


def load_era5_annual(path: Path, metadata_path: Path) -> list[dict]:
    """Load annual ERA5 totals as grid-point reanalysis, not station observations."""
    metadata = json.loads(metadata_path.read_text(encoding="utf-8"))
    coordinates = metadata.get("coordenadas_celda_devuelta") or {}
    latitude, longitude = _num(coordinates.get("latitud")), _num(coordinates.get("longitud"))
    if latitude is None or longitude is None:
        raise ValueError("Metadatos ERA5 sin coordenadas de celda válidas.")
    rows: list[dict] = []
    with path.open("r", encoding="utf-8-sig", newline="") as handle:
        for row in csv.DictReader(handle):
            try:
                year = int(row["anio"])
            except (KeyError, TypeError, ValueError):
                continue
            value = _num(row.get("precipitacion_anual_mm"))
            if value is None or value < 0:
                continue
            rows.append(_record(
                record_id=f"era5-virasoro-grid:precipitation_sum:{year}",
                source_id="era5",
                product_id="era5-annual-grid-cell",
                variable="precipitation_sum",
                value=value,
                unit="mm",
                observation_kind="reanalysis",
                time_start=f"{year}-01-01T00:00:00Z",
                time_end=f"{year}-12-31T23:59:59Z",
                retrieved_at=metadata.get("fecha_consulta_utc", "2026-10-28T19:56:18Z").replace("+00:00", "Z"),
                spatial_support="point",
                location={"latitude": latitude, "longitude": longitude, "grid_id": "era5:-28.0:-56.0"},
                provenance={"source_url": metadata.get("api_url", ERA5_URL), "retrieval_method": "archived ERA5 annual precipitation_sum at returned grid-cell coordinates"},
            ))
    return rows


def build_archived_historical_catalog(root: Path) -> dict:
    """Combine eligible archived sources and existing canonical records, deduplicated."""
    canonical_path = root / "research/observations/catalog.json"
    existing = json.loads(canonical_path.read_text(encoding="utf-8")) if canonical_path.exists() else {"records": []}
    records = list(existing.get("records", [])) if isinstance(existing, dict) else []
    smn_path = root / "docs/datos/smn/observaciones-recientes.json"
    if smn_path.exists():
        smn = json.loads(smn_path.read_text(encoding="utf-8"))
        if isinstance(smn, dict) and isinstance(smn.get("records"), list):
            records.extend(smn["records"])
    recent_path = root / "docs/datos/agroclima/observaciones-recientes.json"
    if recent_path.exists():
        recent = json.loads(recent_path.read_text(encoding="utf-8"))
        if isinstance(recent, dict) and isinstance(recent.get("records"), list):
            records.extend(recent["records"])
    records.extend(load_corrientes_daily(root / "datos/fuentes-externas/corrientes/rainfall-daily.csv"))
    records.extend(load_era5_annual(root / "docs/datos/precipitacion_anual_era5.csv", root / "docs/datos/metadatos_era5.json"))
    unique: dict[str, dict] = {}
    for record in records:
        unique.setdefault(record["record_id"], record)
    return {
        "schema_version": "1.0.0",
        "generated_at_utc": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
        "record_count": len(unique),
        "records": list(unique.values()),
        "source_adapters": [
            {"source_id": "smn", "status": "loaded_if_snapshot_exists", "record_semantics": "official current-weather station reports; quality remains unchecked"},
            {"source_id": "agroclima", "status": "loaded_if_snapshot_exists", "record_semantics": "published station table values; quality remains unchecked"},
            {"source_id": "corrientes_production", "status": "loaded", "record_semantics": "regional reported daily rainfall; not a point station"},
            {"source_id": "era5", "status": "loaded", "record_semantics": "annual reanalysis at ERA5 grid cell; not a station observation"},
            {"source_id": "inta_siga", "status": "not_adapted", "reason": "The archived consolidated file has no verified unit dictionary in the repository; it is not silently normalized."},
        ],
    }
