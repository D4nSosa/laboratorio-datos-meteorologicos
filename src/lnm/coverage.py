"""Build an evidence-based national coverage snapshot from published inventories."""
from __future__ import annotations

from collections import Counter, defaultdict
from datetime import datetime, timezone
from typing import Any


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


def build_coverage_snapshot(
    networks: Any,
    agroclima_inventory: Any,
    agroclima_audit: Any,
    siga_catalog: Any,
    generated_at: datetime | None = None,
) -> dict:
    """Summarize inventory and freshness without inferring variable coverage."""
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
        "schema_version": "1.0.0",
        "generated_at_utc": stamp.isoformat().replace("+00:00", "Z"),
        "geographic_scope": "Argentina",
        "interpretation": [
            "El inventario de una red no demuestra que sus estaciones transmitan datos actuales.",
            "La disponibilidad por variable no se infiere a partir de la existencia de una estación.",
            "Una provincia ausente puede indicar metadatos incompletos y no ausencia de estaciones.",
            "Los estados de frescura corresponden solo a la auditoría identificada y su instante de consulta.",
        ],
        "variable_coverage": "not_assessed",
        "networks": network_summaries,
        "province_inventory_counts": provinces,
        "limitations": [
            "No hay una matriz nacional validada de disponibilidad por variable, estación y período.",
            "SMN y otras redes sin inventario operativo verificable no se cuentan como estaciones en línea.",
            "El catálogo INTA-SIGA vacío o pendiente no se interpreta como ausencia de red.",
        ],
    }
