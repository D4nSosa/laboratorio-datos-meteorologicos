"""Command-line checks and reports for laboratory metadata."""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from .catalog import (
    load_json,
    validate_event_catalog,
    validate_phenomenon_catalog,
    validate_source_catalog,
)
from .coverage import build_coverage_snapshot
from .historical import query_historical_series
from .historical_sources import build_archived_historical_catalog
from .observations import validate_observation_catalog

ROOT = Path(__file__).resolve().parents[2]
DEFAULT_SOURCES = ROOT / "docs" / "datos" / "catalogo-fuentes.json"
DEFAULT_EVENTS = ROOT / "research" / "events" / "catalog.json"
DEFAULT_PHENOMENA = ROOT / "docs" / "datos" / "catalogo-fenomenos.json"
DEFAULT_OBSERVATIONS = ROOT / "research" / "observations" / "catalog.json"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Validaciones y reportes del Laboratorio Meteorológico Nacional"
    )
    parser.add_argument(
        "target",
        choices=("sources", "events", "phenomena", "observations", "coverage", "historical"),
        help="Catálogo o reporte a procesar",
    )
    parser.add_argument("--path", help="Ruta alternativa al catálogo JSON")
    parser.add_argument("--variable", help="Variable canónica para consultas históricas")
    parser.add_argument("--start", help="Inicio ISO-8601 con zona horaria")
    parser.add_argument("--end", help="Fin ISO-8601 con zona horaria")
    parser.add_argument("--station-id", help="Identificador exacto de estación, sin modificar el inventario")
    parser.add_argument("--observation-kind", action="append", help="Tipo de registro; se puede repetir")
    parser.add_argument("--source-id", action="append", help="Fuente canónica; se puede repetir")
    args = parser.parse_args(argv)

    defaults = {
        "sources": DEFAULT_SOURCES,
        "events": DEFAULT_EVENTS,
        "phenomena": DEFAULT_PHENOMENA,
        "observations": DEFAULT_OBSERVATIONS,
    }
    try:
        if args.target == "historical":
            if not args.variable or not args.start or not args.end:
                parser.error("historical requiere --variable, --start y --end.")
            catalog = (
                load_json(Path(args.path))
                if args.path
                else build_archived_historical_catalog(ROOT)
            )
            report = query_historical_series(
                catalog, variable=args.variable, start=args.start, end=args.end,
                station_id=args.station_id,
                observation_kinds=set(args.observation_kind) if args.observation_kind else None,
                source_ids=set(args.source_id) if args.source_id else None,
            )
            print(json.dumps(report, ensure_ascii=False, indent=2))
            return 0

        if args.target == "coverage":
            report = build_coverage_snapshot(
                load_json(ROOT / "docs/datos/redes-estaciones.json"),
                load_json(ROOT / "docs/datos/agroclima/estaciones.json"),
                load_json(ROOT / "docs/datos/agroclima/estado-operativo.json"),
                load_json(ROOT / "docs/datos/siga/estaciones.json"),
                observation_catalog=load_json(DEFAULT_OBSERVATIONS),
            )
            print(json.dumps(report, ensure_ascii=False, indent=2))
            return 0

        path = Path(args.path) if args.path else defaults[args.target]
        catalog = load_json(path)
        if args.target == "sources":
            errors = validate_source_catalog(catalog)
            count = len(catalog.get("sources", []))
        elif args.target == "phenomena":
            errors = validate_phenomenon_catalog(catalog)
            groups = catalog.get("groups", [])
            count = sum(
                len(group.get("phenomena", []))
                for group in groups
                if isinstance(group, dict)
                and isinstance(group.get("phenomena"), list)
            )
        elif args.target == "observations":
            errors = validate_observation_catalog(catalog)
            count = len(catalog.get("records", []))
        else:
            phenomena = load_json(DEFAULT_PHENOMENA)
            errors = validate_event_catalog(catalog, phenomena)
            count = len(catalog.get("events", []))
    except (OSError, ValueError, TypeError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2
    if errors:
        for error in errors:
            print(f"ERROR: {error}", file=sys.stderr)
        return 1
    print(f"OK: {path} — {count} registros validados.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
