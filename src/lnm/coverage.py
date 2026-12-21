"""Build an evidence-based national coverage snapshot from published inventories."""
from __future__ import annotations

from collections import Counter, defaultdict
from datetime import datetime, timezone
from typing import Any

from .observations import validate_observation

ACCEPTED_REFERENCE_QUALITY = {
    "provider_quality_controlled", "structural_check_passed", "scientifically_reviewed"
}


def _items(payload: Any, key: str) -> list[dict]:
    if not isinstance(payload, dict):
        return []
    values = payload.get(key)
    return [item for item in values if isinstance(item, dict)] if isinstance(values, list) else []


def _province(value: Any) -> str | None:
    if not isinstance(value, str):
        return None
    cleaned = " ".join(value.strip().split())
    return cleaned or None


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


def _summarize_variable_coverage(catalog: Any) -> dict | str:
    """Summarize only structurally valid, non-missing records; never infer from inventories."""
    records = _items(catalog, "records")
    if not records:
        return "not_assessed"

    grouped: dict[str, list[dict]] = defaultdict(list)
    rejected = 0
    for record in records:
        if validate_observation(record):
            rejected += 1
            continue
        if record.get("value") is None:
            continue
        grouped[str(record["variable"])].append(record)

    if not grouped:
        return {
            "status": "not_assessed",
            "reason": "No hay registros canónicos válidos con valores presentes.",
            "catalog_record_count": len(records),
            "excluded_invalid_records": rejected,
            "variables": [],
        }

    variables = []
    for variable, rows in sorted(grouped.items()):
        times = [_time(row.get("time_start")) for row in rows]
        times = [value for value in times if value is not None]
        kinds = Counter(str(row.get("observation_kind", "unknown")) for row in rows)
        quality = Counter(
            str((row.get("quality") or {}).get("flag", "unknown"))
            for row in rows if isinstance(row.get("quality"), dict)
        )
        station_rows = [
            row for row in rows
            if row.get("observation_kind") == "station_observation"
            and (row.get("quality") or {}).get("flag") in ACCEPTED_REFERENCE_QUALITY
            and isinstance(row.get("location"), dict)
            and row["location"].get("station_id") is not None
        ]
        stations = {str(row["location"]["station_id"]) for row in station_rows}
        variables.append({
            "variable": variable,
            "record_count": len(rows),
            "observation_kinds": dict(sorted(kinds.items())),
            "quality_flags": dict(sorted(quality.items())),
            "station_reference_eligible_record_count": len(station_rows),
            "station_reference_eligible_station_count": len(stations),
            "first_observation_utc": min(times).isoformat().replace("+00:00", "Z") if times else None,
            "last_observation_utc": max(times).isoformat().replace("+00:00", "Z") if times else None,
            "source_ids": sorted({str(row["source_id"]) for row in rows}),
        })

    return {
        "status": "assessed",
        "catalog_record_count": len(records),
        "valid_non_missing_record_count": sum(len(rows) for rows in grouped.values()),
        "excluded_invalid_records": rejected,
        "variables": variables,
        "interpretation": [
            "La cobertura se calcula únicamente desde registros canónicos presentes y estructuralmente válidos.",
            "Los registros de satélite, radar, reanálisis y pronóstico se mantienen separados de las observaciones de estación.",
            "La elegibilidad para verificación exige observaciones de estación con una bandera de calidad aceptada.",
            "Estos conteos no demuestran cobertura espacial homogénea ni continuidad temporal.",
        ],
    }


def build_coverage_snapshot(
    networks: Any,
    agroclima_inventory: Any,
    agroclima_audit: Any,
    siga_catalog: Any,
    generated_at: datetime | None = None,
    observation_catalog: Any = None,
) -> dict:
    """Summarize inventories and observed variable coverage without conflating them."""
    network_records = _items(networks, "network_records")
    agro_stations = _items(agroclima_inventory, "stations")
    agro_audits = _items(agroclima_audit, "stations")
    siga_stations = _items(siga_catalog, "stations")

    audit_by_id = {
        str(item.get("station_id")): item
        for item in agro_audits
        if item.get("station_id") is not None
    }
    province_counts: dict[str, Counter] = defaultdict(Counter)
    freshness = Counter()
    reachable = 0
    geo_count = 0
    for station in agro_stations:
        station_id = str(station.get("station_id", ""))
        audit = audit_by_id.get(station_id, {})
        province = _province(audit.get("province_text"))
        if province:
            province_counts[province]["agroclima"] += 1
        status = audit.get("freshness_status") or "not_audited"
        freshness[str(status)] += 1
        reachable += int(audit.get("page_reachable") is True)
        geo_count += int(
            isinstance(station.get("latitude"), (int, float))
            and isinstance(station.get("longitude"), (int, float))
        )

    for station in siga_stations:
        province = _province(station.get("province"))
        if province:
            province_counts[province]["inta_siga"] += 1

    network_by_id = {
        str(item.get("network_id")): item
        for item in network_records
        if item.get("network_id")
    }
    network_summaries = []
    for network_id, label, count, extra in (
        ("agroclima", "AgroClima", len(agro_stations), {
            "page_reachable_in_last_audit": reachable,
            "with_coordinates_in_inventory": geo_count,
            "freshness_counts": dict(sorted(freshness.items())),
        }),
        ("inta_siga", "INTA-SIGA", len(siga_stations), {
            "catalogue_status": siga_catalog.get("status") if isinstance(siga_catalog, dict) else "unknown",
        }),
    ):
        metadata = network_by_id.get(network_id, {})
        network_summaries.append({
            "network_id": network_id,
            "name": metadata.get("name", label),
            "inventory_station_count": count,
            "integration_status": metadata.get("integration_status", "not_described"),
            "live_station_health": metadata.get("live_station_health", "not_verified"),
            **extra,
        })

    provinces = [
        {"province": name, **dict(sorted(counts.items()))}
        for name, counts in sorted(province_counts.items())
    ]
    stamp = (generated_at or datetime.now(timezone.utc)).astimezone(timezone.utc)
    return {
        "schema_version": "1.1.0",
        "generated_at_utc": stamp.isoformat().replace("+00:00", "Z"),
        "geographic_scope": "Argentina",
        "interpretation": [
            "El inventario de una red no demuestra que sus estaciones transmitan datos actuales.",
            "La disponibilidad por variable no se infiere a partir de la existencia de una estación.",
            "Una provincia ausente puede indicar metadatos incompletos y no ausencia de estaciones.",
            "Los estados de frescura corresponden solo a la auditoría identificada y su instante de consulta.",
        ],
        "variable_coverage": _summarize_variable_coverage(observation_catalog),
        "networks": network_summaries,
        "province_inventory_counts": provinces,
        "limitations": [
            "La cobertura efectiva depende de la distribución espacial y temporal de los registros disponibles.",
            "SMN y otras redes sin inventario operativo verificable no se cuentan como estaciones en línea.",
            "El catálogo INTA-SIGA vacío o pendiente no se interpreta como ausencia de red.",
        ],
    }
