"""Reproducible historical queries over canonical observations.

This module deliberately returns source records rather than interpolating or
combining unlike products. Every returned value keeps its original unit,
observation kind, quality flag and provenance.
"""
from __future__ import annotations

from collections import Counter
from datetime import datetime, timezone
from typing import Any

from .observations import parse_timestamp, validate_observation


def query_historical_series(
    catalog: Any,
    *,
    variable: str,
    start: str,
    end: str,
    station_id: str | None = None,
    observation_kinds: set[str] | None = None,
    source_ids: set[str] | None = None,
    include_invalid: bool = False,
) -> dict:
    """Return canonical records in a UTC interval without inventing values."""
    if not isinstance(variable, str) or not variable.strip():
        raise ValueError("variable debe ser texto no vacío.")
    start_at = parse_timestamp(start, "start").astimezone(timezone.utc)
    end_at = parse_timestamp(end, "end").astimezone(timezone.utc)
    if start_at > end_at:
        raise ValueError("start no puede ser posterior a end.")
    if not isinstance(catalog, dict) or not isinstance(catalog.get("records"), list):
        raise ValueError("El catálogo debe contener records como lista.")

    selected: list[dict] = []
    excluded_invalid = 0
    excluded_out_of_range = 0
    for record in catalog["records"]:
        errors = validate_observation(record)
        if errors:
            excluded_invalid += 1
            if include_invalid:
                continue
            continue
        if record["variable"] != variable:
            continue
        record_start = parse_timestamp(record["time_start"], "time_start").astimezone(timezone.utc)
        record_end = parse_timestamp(record["time_end"], "time_end").astimezone(timezone.utc)
        if record_end < start_at or record_start > end_at:
            excluded_out_of_range += 1
            continue
        if observation_kinds and record["observation_kind"] not in observation_kinds:
            continue
        if source_ids and record["source_id"] not in source_ids:
            continue
        if station_id is not None:
            location = record.get("location") or {}
            if str(location.get("station_id", "")) != str(station_id):
                continue
        selected.append(record)

    selected.sort(key=lambda item: (
        parse_timestamp(item["time_start"], "time_start").astimezone(timezone.utc),
        str(item["source_id"]), str(item["record_id"]),
    ))
    units = Counter(item["unit"] for item in selected)
    kinds = Counter(item["observation_kind"] for item in selected)
    quality = Counter((item.get("quality") or {}).get("flag", "unknown") for item in selected)
    timestamps = [
        parse_timestamp(item["time_start"], "time_start").astimezone(timezone.utc)
        for item in selected
    ]
    return {
        "schema_version": "1.0.0",
        "query": {
            "variable": variable,
            "start_utc": start_at.isoformat().replace("+00:00", "Z"),
            "end_utc": end_at.isoformat().replace("+00:00", "Z"),
            "station_id": station_id,
            "observation_kinds": sorted(observation_kinds) if observation_kinds else None,
            "source_ids": sorted(source_ids) if source_ids else None,
        },
        "status": "records_available" if selected else "no_matching_records",
        "record_count": len(selected),
        "first_record_utc": timestamps[0].isoformat().replace("+00:00", "Z") if timestamps else None,
        "last_record_utc": timestamps[-1].isoformat().replace("+00:00", "Z") if timestamps else None,
        "unit_counts": dict(sorted(units.items())),
        "observation_kind_counts": dict(sorted(kinds.items())),
        "quality_flag_counts": dict(sorted(quality.items())),
        "excluded_invalid_record_count": excluded_invalid,
        "excluded_out_of_range_count": excluded_out_of_range,
        "records": selected,
        "limitations": [
            "No se interpolan ni completan períodos sin observaciones.",
            "No se convierten unidades ni se mezclan tipos de observación.",
            "Un intervalo sin registros no demuestra ausencia del fenómeno.",
            "La consulta no implica cobertura espacial o temporal continua.",
        ],
    }
