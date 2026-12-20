"""Command-line checks for laboratory metadata."""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

from .catalog import (
    load_json,
    validate_event_catalog,
    validate_phenomenon_catalog,
    validate_source_catalog,
)
from .observations import validate_observation_catalog

ROOT = Path(__file__).resolve().parents[2]
DEFAULT_SOURCES = ROOT / "docs" / "datos" / "catalogo-fuentes.json"
DEFAULT_EVENTS = ROOT / "research" / "events" / "catalog.json"
DEFAULT_PHENOMENA = ROOT / "docs" / "datos" / "catalogo-fenomenos.json"
DEFAULT_OBSERVATIONS = ROOT / "research" / "observations" / "catalog.json"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Validaciones de metadatos del Laboratorio Meteorológico Nacional"
    )
    parser.add_argument(
        "target",
        choices=("sources", "events", "phenomena", "observations"),
        help="Catálogo a validar",
    )
    parser.add_argument("--path", help="Ruta alternativa al catálogo JSON")
    args = parser.parse_args(argv)
    defaults = {
        "sources": DEFAULT_SOURCES,
        "events": DEFAULT_EVENTS,
        "phenomena": DEFAULT_PHENOMENA,
        "observations": DEFAULT_OBSERVATIONS,
    }
    path = Path(args.path) if args.path else defaults[args.target]
    try:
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
