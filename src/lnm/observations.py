"""Canonical observation records and validation for heterogeneous weather data."""
from __future__ import annotations

from datetime import datetime
from math import isfinite
from typing import Any

OBSERVATION_KINDS = {
    "station_observation",
    "hydrometric_observation",
    "satellite_estimate",
    "radar_product",
    "lightning_product",
    "reanalysis",
    "forecast",
    "derived",
}
SPATIAL_SUPPORTS = {"station", "point", "grid_cell", "polygon", "basin", "region"}
QUALITY_FLAGS = {
    "unchecked", "provider_quality_controlled", "structural_check_passed",
    "scientifically_reviewed", "suspect", "rejected",
}
MISSING_REASONS = {
    "not_reported", "sensor_unavailable", "quality_rejected",
    "outside_coverage", "not_applicable", "unknown",
}


def parse_timestamp(value: Any, field: str) -> datetime:
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{field} debe ser una fecha ISO-8601.")
    try:
        parsed = datetime.fromisoformat(value.strip().replace("Z", "+00:00"))
    except ValueError as exc:
        raise ValueError(f"{field} no es una fecha ISO-8601 válida.") from exc
    if parsed.tzinfo is None or parsed.utcoffset() is None:
        raise ValueError(f"{field} debe incluir zona horaria.")
    return parsed


def _non_empty(value: Any) -> bool:
    return isinstance(value, str) and bool(value.strip())


def validate_observation(record: Any) -> list[str]:
    """Validate one canonical record without coercing provider values."""
    if not isinstance(record, dict):
        return ["El registro debe ser un objeto."]
    errors: list[str] = []
    required = {
        "record_id", "source_id", "product_id", "variable", "value", "unit",
        "observation_kind", "time_start", "time_end", "retrieved_at",
        "spatial_support", "quality", "provenance",
    }
    missing = sorted(required - record.keys())
    if missing:
        return ["Faltan campos obligatorios: " + ", ".join(missing)]

    for field in ("record_id", "source_id", "product_id", "variable", "unit"):
        if not _non_empty(record.get(field)):
            errors.append(f"{field} debe ser texto no vacío.")

    if not isinstance(record.get("observation_kind"), str) or record.get("observation_kind") not in OBSERVATION_KINDS:
        errors.append("observation_kind no pertenece al vocabulario permitido.")

    if not isinstance(record.get("spatial_support"), str) or record.get("spatial_support") not in SPATIAL_SUPPORTS:
        errors.append("spatial_support no pertenece al vocabulario permitido.")

    quality = record.get("quality")
    if not isinstance(quality, dict):
        errors.append("quality debe ser un objeto.")
    elif not isinstance(quality.get("flag"), str) or quality.get("flag") not in QUALITY_FLAGS:
        errors.append("quality.flag no pertenece al vocabulario permitido.")

    times: dict[str, datetime] = {}
    for field in ("time_start", "time_end", "retrieved_at"):
        try:
            times[field] = parse_timestamp(record.get(field), field)
        except ValueError as exc:
            errors.append(str(exc))
    if "time_start" in times and "time_end" in times and times["time_end"] < times["time_start"]:
        errors.append("time_end no puede preceder a time_start.")

    value = record.get("value")
    if value is None:
        if not isinstance(record.get("missing_reason"), str) or record.get("missing_reason") not in MISSING_REASONS:
            errors.append("Un valor null requiere missing_reason válido.")
    else:
        if isinstance(value, bool) or not isinstance(value, (int, float)) or not isfinite(value):
            errors.append("value debe ser un número finito o null.")
        elif "missing_reason" in record:
            errors.append("Un registro con valor no debe incluir missing_reason.")

    support = record.get("spatial_support")
    location = record.get("location")
    if not isinstance(location, dict):
        errors.append("location debe ser un objeto.")
    elif support == "station":
        if not _non_empty(location.get("station_id")):
            errors.append("location.station_id es obligatorio para soporte station.")
    elif support in {"point", "grid_cell"}:
        lat, lon = location.get("latitude"), location.get("longitude")
        if (
            isinstance(lat, bool) or not isinstance(lat, (int, float))
            or not isfinite(lat) or not -90 <= lat <= 90
        ):
            errors.append("location.latitude debe estar entre -90 y 90.")
        if (
            isinstance(lon, bool) or not isinstance(lon, (int, float))
            or not isfinite(lon) or not -180 <= lon <= 180
        ):
            errors.append("location.longitude debe estar entre -180 y 180.")
        if support == "grid_cell" and not _non_empty(location.get("grid_id")):
            errors.append("location.grid_id es obligatorio para soporte grid_cell.")
    elif support in {"polygon", "basin", "region"}:
        if not _non_empty(location.get("geometry_ref")):
            errors.append("location.geometry_ref es obligatorio para soporte espacial agregado.")

    if "uncertainty" in record:
        uncertainty = record["uncertainty"]
        if not isinstance(uncertainty, dict) or not _non_empty(uncertainty.get("method")):
            errors.append("uncertainty debe incluir un método no vacío.")
        elif "value" in uncertainty and (
            isinstance(uncertainty["value"], bool)
            or not isinstance(uncertainty["value"], (int, float))
            or not isfinite(uncertainty["value"])
            or uncertainty["value"] < 0
        ):
            errors.append("uncertainty.value debe ser un número finito no negativo.")

    provenance = record.get("provenance")
    if not isinstance(provenance, dict):
        errors.append("provenance debe ser un objeto.")
    else:
        source_url = provenance.get("source_url")
        if not isinstance(source_url, str) or not source_url.startswith("https://"):
            errors.append("provenance.source_url debe ser HTTPS.")
        if not _non_empty(provenance.get("retrieval_method")):
            errors.append("provenance.retrieval_method debe ser texto no vacío.")

    return errors


def validate_observation_catalog(catalog: Any) -> list[str]:
    if not isinstance(catalog, dict):
        return ["El catálogo de observaciones debe ser un objeto."]
    records = catalog.get("records")
    if not isinstance(records, list):
        return ["records debe ser una lista."]
    errors: list[str] = []
    seen: set[str] = set()
    for index, record in enumerate(records):
        prefix = f"records[{index}]"
        for error in validate_observation(record):
            errors.append(f"{prefix}: {error}")
        if isinstance(record, dict):
            identifier = record.get("record_id")
            if _non_empty(identifier):
                if identifier in seen:
                    errors.append(f"{prefix}.record_id duplicado: {identifier}.")
                seen.add(identifier)
    return errors
