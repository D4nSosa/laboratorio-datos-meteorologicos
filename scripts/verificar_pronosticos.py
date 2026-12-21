#!/usr/bin/env python3
"""Score archived forecast records against canonical station observations."""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from lnm.verification import verify_forecasts  # noqa: E402


def records(path: Path, key: str) -> list[dict]:
    payload = json.loads(path.read_text(encoding="utf-8"))
    if isinstance(payload, list):
        return payload
    if not isinstance(payload, dict) or not isinstance(payload.get(key), list):
        raise ValueError(f"{path}: se esperaba una lista o un objeto con '{key}'.")
    return payload[key]


def main() -> int:
    parser = argparse.ArgumentParser(description="Verificación reproducible de pronósticos.")
    parser.add_argument("--forecasts", required=True, type=Path, help="JSON con forecast records.")
    parser.add_argument("--observations", required=True, type=Path, help="JSON canónico de observaciones.")
    parser.add_argument("--output", type=Path, help="Ruta de salida JSON; por defecto stdout.")
    parser.add_argument("--precipitation-threshold-mm", type=float, default=1.0)
    args = parser.parse_args()
    try:
        forecast_rows = records(args.forecasts, "records")
        observation_rows = records(args.observations, "records")
        report = verify_forecasts(forecast_rows, observation_rows, args.precipitation_threshold_mm)
    except (OSError, ValueError, TypeError, json.JSONDecodeError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2
    rendered = json.dumps(report, ensure_ascii=False, indent=2) + "\n"
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(rendered, encoding="utf-8")
    else:
        print(rendered, end="")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
