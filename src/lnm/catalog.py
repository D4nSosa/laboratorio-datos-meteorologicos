"""Validation helpers for the public source, phenomenon and event catalogues."""
from __future__ import annotations
import json
from pathlib import Path
from typing import Any

ALLOWED_SOURCE_STATUSES = {"archived", "operational", "documented", "not_integrated", "investigation_required"}
REQUIRED_SOURCE_FIELDS = {"id", "name", "organization", "type", "status", "products", "variables", "temporal_resolution", "spatial_resolution", "coverage", "url", "limitations"}

def load_json(path: str | Path) -> Any:
    with Path(path).open(encoding="utf-8") as stream:
        return json.load(stream)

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
        if not isinstance(source_id, str) or not source_id.strip():
            errors.append(f"{prefix}.id debe ser texto no vacío.")
        elif source_id in seen:
            errors.append(f"Identificador de fuente duplicado: {source_id}.")
        else:
            seen.add(source_id)
        if source.get("status") not in ALLOWED_SOURCE_STATUSES:
            errors.append(f"{prefix}.status no pertenece al vocabulario permitido.")
        for field in ("products", "variables"):
            if not isinstance(source.get(field), list) or not source.get(field):
                errors.append(f"{prefix}.{field} debe ser una lista no vacía.")
        url = source.get("url", "")
        if not isinstance(url, str) or not url.startswith("https://"):
            errors.append(f"{prefix}.url debe ser una URL HTTPS.")
    return errors

def phenomenon_ids(catalog: dict[str, Any]) -> set[str]:
    return {
        item.get("id")
        for group in catalog.get("groups", []) if isinstance(group, dict)
        for item in group.get("phenomena", []) if isinstance(item, dict)
        if isinstance(item.get("id"), str)
    }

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
        if not isinstance(group_id, str) or not group_id.strip() or group_id in group_ids:
            errors.append(f"{prefix}.id debe ser único y no vacío.")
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
            if not isinstance(pid, str) or not pid.strip() or pid in phenomenon_seen:
                errors.append(f"{pfx}.id debe ser único y no vacío.")
            phenomenon_seen.add(pid)
            if not isinstance(phenomenon.get("label"), str) or not phenomenon["label"].strip():
                errors.append(f"{pfx}.label debe ser texto no vacío.")
            if not isinstance(phenomenon.get("variables"), list) or not phenomenon["variables"]:
                errors.append(f"{pfx}.variables debe ser una lista no vacía.")
            if not isinstance(phenomenon.get("evidence"), list) or not phenomenon["evidence"]:
                errors.append(f"{pfx}.evidence debe definir evidencias esperadas.")
    variables = catalog.get("variable_definitions", [])
    if not isinstance(variables, list):
        errors.append("variable_definitions debe ser una lista.")
    else:
        variable_ids = [v.get("id") for v in variables if isinstance(v, dict)]
        if len(variable_ids) != len(set(variable_ids)):
            errors.append("variable_definitions contiene identificadores duplicados.")
    return errors

def validate_event_catalog(catalog: dict[str, Any], phenomena: dict[str, Any] | None = None) -> list[str]:
    if not isinstance(catalog, dict):
        return ["El catálogo de eventos debe ser un objeto JSON."]
    events = catalog.get("events")
    if not isinstance(events, list):
        return ["events debe ser una lista."]
    errors: list[str] = []
    seen: set[str] = set()
    allowed_phenomena = phenomenon_ids(phenomena) if phenomena else None
    required = {"event_id", "phenomenon", "start_time", "end_time", "region", "status", "evidence"}
    for index, event in enumerate(events):
        prefix = f"events[{index}]"
        if not isinstance(event, dict):
            errors.append(f"{prefix} debe ser un objeto.")
            continue
        missing = sorted(required - event.keys())
        if missing:
            errors.append(f"{prefix} no contiene: {', '.join(missing)}.")
            continue
        event_id = event["event_id"]
        if not isinstance(event_id, str) or not event_id.strip() or event_id in seen:
            errors.append(f"{prefix}.event_id debe ser único y no vacío.")
        seen.add(event_id)
        if event["status"] not in {"candidate", "reviewed", "confirmed", "rejected"}:
            errors.append(f"{prefix}.status no es válido.")
        if allowed_phenomena is not None and event["phenomenon"] not in allowed_phenomena:
            errors.append(f"{prefix}.phenomenon no existe en el catálogo nacional.")
        if not isinstance(event["evidence"], list) or not event["evidence"]:
            errors.append(f"{prefix}.evidence debe contener al menos una evidencia.")
        if event.get("end_time") is not None and event.get("start_time") and event["end_time"] < event["start_time"]:
            errors.append(f"{prefix}.end_time no puede preceder a start_time.")
    return errors
