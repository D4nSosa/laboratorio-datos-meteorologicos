"""Validation helpers for the public source, phenomenon and event catalogues."""
from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path
from typing import Any

ALLOWED_SOURCE_STATUSES = {
    "archived", "operational", "documented", "not_integrated",
    "investigation_required",
}
ALLOWED_EVENT_STATUSES = {"candidate", "reviewed", "confirmed", "rejected"}
REQUIRED_SOURCE_FIELDS = {
    "id", "name", "organization", "type", "status", "products",
    "variables", "temporal_resolution", "spatial_resolution",
    "coverage", "url", "limitations",
}


def load_json(path: str | Path) -> Any:
    with Path(path).open(encoding="utf-8") as stream:
        return json.load(stream)


def _non_empty_string(value: Any) -> bool:
    return isinstance(value, str) and bool(value.strip())


def _parse_datetime(value: Any) -> datetime | None:
    """Parse an ISO-8601 timestamp and require an explicit UTC offset."""
    if not _non_empty_string(value):
        return None
    try:
        parsed = datetime.fromisoformat(value.strip().replace("Z", "+00:00"))
    except ValueError:
        return None
    if parsed.tzinfo is None or parsed.utcoffset() is None:
        return None
    return parsed


def validate_source_catalog(catalog: dict[str, Any]) -> list[str]:
    errors: list[str] = []
    if not isinstance(catalog, dict):
        return ["El catálogo debe ser un objeto JSON."]
    if not catalog.get("schema_version"):
        errors.append("Falta schema_version.")
    sources = catalog.get("sources")
    if not isinstance(sources, list):
        return errors + ["sources debe ser una lista."]
    seen: set[str] = set()
    for index, source in enumerate(sources):
        prefix = f"sources[{index}]"
        if not isinstance(source, dict):
            errors.append(f"{prefix} debe ser un objeto.")
            continue
        missing = sorted(REQUIRED_SOURCE_FIELDS - source.keys())
        if missing:
            errors.append(f"{prefix} no contiene: {', '.join(missing)}.")
        source_id = source.get("id")
        if not _non_empty_string(source_id):
            errors.append(f"{prefix}.id debe ser texto no vacío.")
        elif source_id in seen:
            errors.append(f"Identificador de fuente duplicado: {source_id}.")
        else:
            seen.add(source_id)
        if not isinstance(source.get("status"), str) or source.get("status") not in ALLOWED_SOURCE_STATUSES:
            errors.append(f"{prefix}.status no pertenece al vocabulario permitido.")
        for field in ("products", "variables"):
            values = source.get(field)
            if not isinstance(values, list) or not values:
                errors.append(f"{prefix}.{field} debe ser una lista no vacía.")
        url = source.get("url", "")
        if not isinstance(url, str) or not url.startswith("https://"):
            errors.append(f"{prefix}.url debe ser una URL HTTPS.")
    return errors


def phenomenon_ids(catalog: Any) -> set[str]:
    """Return only valid phenomenon IDs; tolerate malformed catalogue shapes."""
    if not isinstance(catalog, dict):
        return set()
    groups = catalog.get("groups")
    if not isinstance(groups, list):
        return set()
    identifiers: set[str] = set()
    for group in groups:
        if not isinstance(group, dict):
            continue
        phenomena = group.get("phenomena")
        if not isinstance(phenomena, list):
            continue
        for item in phenomena:
            if isinstance(item, dict):
                identifier = item.get("id")
                if _non_empty_string(identifier):
                    identifiers.add(identifier)
    return identifiers


def validate_phenomenon_catalog(catalog: dict[str, Any]) -> list[str]:
    if not isinstance(catalog, dict):
        return ["El catálogo de fenómenos debe ser un objeto JSON."]
    errors: list[str] = []
    if not catalog.get("schema_version"):
        errors.append("Falta schema_version.")
    groups = catalog.get("groups")
    if not isinstance(groups, list) or not groups:
        return errors + ["groups debe ser una lista no vacía."]

    group_ids: set[str] = set()
    phenomenon_seen: set[str] = set()
    for index, group in enumerate(groups):
        prefix = f"groups[{index}]"
        if not isinstance(group, dict):
            errors.append(f"{prefix} debe ser un objeto.")
            continue

        group_id = group.get("id")
        if not _non_empty_string(group_id):
            errors.append(f"{prefix}.id debe ser texto no vacío y único.")
        elif group_id in group_ids:
            errors.append(f"{prefix}.id debe ser texto no vacío y único.")
        else:
            group_ids.add(group_id)

        phenomena = group.get("phenomena")
        if not isinstance(phenomena, list) or not phenomena:
            errors.append(f"{prefix}.phenomena debe ser una lista no vacía.")
            continue

        for p_index, phenomenon in enumerate(phenomena):
            pfx = f"{prefix}.phenomena[{p_index}]"
            if not isinstance(phenomenon, dict):
                errors.append(f"{pfx} debe ser un objeto.")
                continue

            pid = phenomenon.get("id")
            if not _non_empty_string(pid):
                errors.append(f"{pfx}.id debe ser texto no vacío y único.")
            elif pid in phenomenon_seen:
                errors.append(f"{pfx}.id debe ser texto no vacío y único.")
            else:
                phenomenon_seen.add(pid)

            if not _non_empty_string(phenomenon.get("label")):
                errors.append(f"{pfx}.label debe ser texto no vacío.")
            for field in ("variables", "evidence"):
                values = phenomenon.get(field)
                if (
                    not isinstance(values, list)
                    or not values
                    or any(not _non_empty_string(value) for value in values)
                ):
                    errors.append(f"{pfx}.{field} debe ser una lista no vacía de textos.")

    variables = catalog.get("variable_definitions", [])
    if not isinstance(variables, list):
        errors.append("variable_definitions debe ser una lista.")
    else:
        variable_ids: list[str] = []
        for index, variable in enumerate(variables):
            if not isinstance(variable, dict):
                errors.append(f"variable_definitions[{index}] debe ser un objeto.")
                continue
            variable_id = variable.get("id")
            if not _non_empty_string(variable_id):
                errors.append(f"variable_definitions[{index}].id debe ser texto no vacío.")
            else:
                variable_ids.append(variable_id)
        if len(variable_ids) != len(set(variable_ids)):
            errors.append("variable_definitions contiene identificadores duplicados.")
    return errors


def validate_event_catalog(
    catalog: dict[str, Any],
    phenomena: dict[str, Any] | None = None,
) -> list[str]:
    if not isinstance(catalog, dict):
        return ["El catálogo de eventos debe ser un objeto JSON."]
    events = catalog.get("events")
    if not isinstance(events, list):
        return ["events debe ser una lista."]

    errors: list[str] = []
    seen: set[str] = set()
    allowed_phenomena = phenomenon_ids(phenomena) if phenomena is not None else None
    required = {"event_id", "phenomenon", "start_time", "region", "status", "evidence"}

    for index, event in enumerate(events):
        prefix = f"events[{index}]"
        if not isinstance(event, dict):
            errors.append(f"{prefix} debe ser un objeto.")
            continue
        missing = sorted(required - event.keys())
        if missing:
            errors.append(f"{prefix} no contiene: {', '.join(missing)}.")
            continue

        event_id = event.get("event_id")
        if not _non_empty_string(event_id):
            errors.append(f"{prefix}.event_id debe ser texto no vacío y único.")
        elif event_id in seen:
            errors.append(f"{prefix}.event_id debe ser texto no vacío y único.")
        else:
            seen.add(event_id)

        phenomenon = event.get("phenomenon")
        if not _non_empty_string(phenomenon):
            errors.append(f"{prefix}.phenomenon debe ser texto no vacío.")
        elif allowed_phenomena is not None and phenomenon not in allowed_phenomena:
            errors.append(f"{prefix}.phenomenon no existe en el catálogo nacional.")

        if not isinstance(event.get("status"), str) or event.get("status") not in ALLOWED_EVENT_STATUSES:
            errors.append(f"{prefix}.status no es válido.")

        region = event.get("region")
        if not isinstance(region, dict) or not _non_empty_string(region.get("description")):
            errors.append(f"{prefix}.region debe incluir una descripción no vacía.")

        start_time = _parse_datetime(event.get("start_time"))
        if start_time is None:
            errors.append(f"{prefix}.start_time debe ser una fecha ISO-8601 con zona horaria.")

        end_value = event.get("end_time")
        if end_value is not None:
            end_time = _parse_datetime(end_value)
            if end_time is None:
                errors.append(f"{prefix}.end_time debe ser null o una fecha ISO-8601 con zona horaria.")
            elif start_time is not None and end_time < start_time:
                errors.append(f"{prefix}.end_time no puede preceder a start_time.")

        evidence = event.get("evidence")
        if not isinstance(evidence, list) or not evidence:
            errors.append(f"{prefix}.evidence debe contener al menos una evidencia.")
        else:
            for evidence_index, item in enumerate(evidence):
                evidence_prefix = f"{prefix}.evidence[{evidence_index}]"
                if not isinstance(item, dict):
                    errors.append(f"{evidence_prefix} debe ser un objeto.")
                    continue
                for field in ("type", "source"):
                    if not _non_empty_string(item.get(field)):
                        errors.append(f"{evidence_prefix}.{field} debe ser texto no vacío.")
                if _parse_datetime(item.get("observed_at")) is None:
                    errors.append(
                        f"{evidence_prefix}.observed_at debe ser una fecha ISO-8601 con zona horaria."
                    )

    return errors
