"""Deterministic forecast verification against independent station observations.

Only station observations with acceptable quality flags are eligible as references.
Gridded reanalysis, satellite estimates and other forecasts are never treated as truth.
"""
from __future__ import annotations

from collections import defaultdict
from datetime import datetime, timezone
from math import sqrt
from typing import Any

ACCEPTED_QUALITY = {"provider_quality_controlled", "structural_check_passed", "scientifically_reviewed"}
ALLOWED_REFERENCE_KINDS = {"station_observation"}


def _time(value: Any) -> datetime | None:
    if not isinstance(value, str):
        return None
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return None
    if parsed.tzinfo is None or parsed.utcoffset() is None:
        return None
    return parsed.astimezone(timezone.utc)


def _number(value: Any) -> float | None:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    result = float(value)
    return result if result == result and abs(result) != float("inf") else None


def _station_id(record: dict[str, Any]) -> str | None:
    location = record.get("location")
    if not isinstance(location, dict):
        return None
    value = location.get("station_id") or location.get("verification_station_id")
    return str(value).strip() if value is not None and str(value).strip() else None


def _reference_key(record: dict[str, Any]) -> tuple[str, str, str, str] | None:
    station = _station_id(record)
    when = _time(record.get("time_start"))
    if not station or when is None:
        return None
    return station, str(record.get("variable", "")), when.isoformat(), str(record.get("unit", ""))


def _lead_hours(record: dict[str, Any], valid: datetime) -> float | None:
    issued = _time(record.get("issued_at"))
    return (valid - issued).total_seconds() / 3600 if issued is not None else _number(record.get("lead_hours"))


def verify_forecasts(forecasts: list[dict[str, Any]], observations: list[dict[str, Any]], precipitation_threshold_mm: float = 1.0) -> dict[str, Any]:
    """Pair forecasts with same-station, same-valid-time observations and score them."""
    if precipitation_threshold_mm < 0:
        raise ValueError("El umbral de precipitación no puede ser negativo.")
    reference_index: dict[tuple[str, str, str, str], list[dict[str, Any]]] = defaultdict(list)
    excluded_observations = 0
    for observation in observations:
        if not isinstance(observation, dict):
            excluded_observations += 1
            continue
        quality = observation.get("quality")
        flag = quality.get("flag") if isinstance(quality, dict) else None
        if observation.get("observation_kind") not in ALLOWED_REFERENCE_KINDS or flag not in ACCEPTED_QUALITY:
            excluded_observations += 1
            continue
        key, value = _reference_key(observation), _number(observation.get("value"))
        if key is None or value is None:
            excluded_observations += 1
            continue
        reference_index[key].append(observation)

    groups: dict[tuple[str, str, float], list[tuple[float, float]]] = defaultdict(list)
    skipped = defaultdict(int)
    used_pairs = 0
    for forecast in forecasts:
        if not isinstance(forecast, dict):
            skipped["invalid_forecast_record"] += 1
            continue
        if forecast.get("observation_kind") != "forecast":
            skipped["not_a_forecast"] += 1
            continue
        valid, value = _time(forecast.get("valid_time") or forecast.get("time_start")), _number(forecast.get("value"))
        if valid is None or value is None:
            skipped["invalid_time_or_value"] += 1
            continue
        station = _station_id(forecast)
        if not station:
            skipped["missing_station_identity"] += 1
            continue
        key = (station, str(forecast.get("variable", "")), valid.isoformat(), str(forecast.get("unit", "")))
        candidates = reference_index.get(key, [])
        if len(candidates) != 1:
            skipped["no_unique_station_reference"] += 1
            continue
        observed = _number(candidates[0].get("value"))
        lead = _lead_hours(forecast, valid)
        if observed is None or lead is None or lead < 0:
            skipped["invalid_reference_or_lead"] += 1
            continue
        model = str(forecast.get("model") or forecast.get("product_id") or "unknown")
        variable = str(forecast.get("variable") or "unknown")
        groups[(model, variable, lead)].append((value, observed))
        used_pairs += 1

    results = []
    for (model, variable, lead), pairs in sorted(groups.items()):
        errors = [predicted - observed for predicted, observed in pairs]
        item: dict[str, Any] = {
            "model": model, "variable": variable, "lead_hours": lead, "sample_count": len(pairs),
            "bias": sum(errors) / len(errors),
            "mae": sum(abs(error) for error in errors) / len(errors),
            "rmse": sqrt(sum(error * error for error in errors) / len(errors)),
        }
        if variable in {"precipitation", "precipitation_sum", "precipitation_mm"}:
            threshold = precipitation_threshold_mm
            hits = sum(p >= threshold and o >= threshold for p, o in pairs)
            misses = sum(p < threshold <= o for p, o in pairs)
            false_alarms = sum(p >= threshold and o < threshold for p, o in pairs)
            item["precipitation_event"] = {
                "threshold_mm": threshold, "hits": hits, "misses": misses, "false_alarms": false_alarms,
                "pod": hits / (hits + misses) if hits + misses else None,
                "far": false_alarms / (hits + false_alarms) if hits + false_alarms else None,
                "csi": hits / (hits + misses + false_alarms) if hits + misses + false_alarms else None,
            }
        results.append(item)
    return {
        "schema_version": "1.0.0",
        "method": "same_station_same_valid_time_exact_unit",
        "reference_policy": "quality_controlled_station_observations_only",
        "precipitation_threshold_mm": precipitation_threshold_mm,
        "forecast_records": len(forecasts),
        "eligible_station_observations": sum(len(items) for items in reference_index.values()),
        "excluded_observations": excluded_observations,
        "paired_samples": used_pairs,
        "skipped_forecasts": dict(sorted(skipped.items())),
        "scores": results,
        "limitations": [
            "Las métricas solo representan los pares observados y emparejados; no implican cobertura nacional.",
            "No se usan reanálisis, satélite ni otros pronósticos como verdad de referencia.",
            "La coincidencia espacial exige identidad de estación; no se aproxima una grilla a una estación.",
            "Las métricas de precipitación dependen del umbral declarado y no sustituyen la evaluación probabilística.",
        ],
    }
