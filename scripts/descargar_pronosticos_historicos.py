#!/usr/bin/env python3
"""Download fixed-lead archived model forecasts from Open-Meteo Previous Runs API."""
from __future__ import annotations
import argparse, json, sys
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import Request, urlopen

ENDPOINT = "https://previous-runs-api.open-meteo.com/v1/forecast"
VARIABLES = ("temperature_2m", "precipitation", "wind_speed_10m")
UNITS_FALLBACK = {"temperature_2m": "°C", "precipitation": "mm", "wind_speed_10m": "km/h"}


def build_records(payload, station_id, latitude, longitude, model, retrieved_at, location_kind="station", location_id=None):
    hourly = payload.get("hourly") or {}
    times = hourly.get("time") or []
    units = payload.get("hourly_units") or {}
    records = []
    for lead_day in range(1, 8):
        lead_hours = lead_day * 24
        for variable in VARIABLES:
            key = f"{variable}_previous_day{lead_day}"
            values = hourly.get(key) or []
            unit = units.get(key, UNITS_FALLBACK[variable])
            for index, valid_text in enumerate(times):
                if index >= len(values) or values[index] is None:
                    continue
                try:
                    valid = datetime.fromisoformat(valid_text.replace("Z", "+00:00"))
                except (TypeError, ValueError):
                    continue
                # The request explicitly asks for timezone=UTC; API timestamps may omit the Z suffix.
                if valid.tzinfo is None:
                    valid = valid.replace(tzinfo=timezone.utc)
                if valid.utcoffset() is None:
                    continue
                value = values[index]
                if isinstance(value, bool) or not isinstance(value, (int, float)):
                    continue
                valid_utc = valid.astimezone(timezone.utc)
                records.append({
                    "record_id": f"open-meteo-{model}-{station_id}-{variable}-{lead_hours}-{valid_utc.strftime('%Y%m%dT%H%M')}",
                    "source_id": "open_meteo_previous_runs", "product_id": model, "model": model,
                    "variable": variable, "value": value, "unit": unit, "observation_kind": "forecast",
                    "valid_time": valid_utc.isoformat().replace("+00:00", "Z"),
                    "lead_hours": lead_hours, "lead_definition": f"fixed_offset_{lead_hours}h_before_valid_time",
                    "spatial_support": "point",
                    "location": {
                        **({"verification_station_id": str(station_id)} if location_kind == "station" else {"reference_point_id": str(location_id or station_id)}),
                        "latitude": latitude, "longitude": longitude
                    },
                    "quality": {"flag": "unchecked", "notes": "Pronóstico de modelo muestreado en coordenadas de estación; no es una observación."},
                    "provenance": {"source_url": ENDPOINT, "retrieval_method": "Open-Meteo Previous Runs API", "retrieved_at": retrieved_at},
                })
    return records


def main():
    parser = argparse.ArgumentParser(description="Descarga pronósticos archivados por anticipación fija (1–7 días).")
    parser.add_argument("--station-id")
    parser.add_argument("--location-id")
    parser.add_argument("--location-kind", choices=("station", "point"), default="station")
    parser.add_argument("--latitude", required=True, type=float)
    parser.add_argument("--longitude", required=True, type=float)
    parser.add_argument("--model", default="ecmwf_ifs025")
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    if not -90 <= args.latitude <= 90 or not -180 <= args.longitude <= 180:
        parser.error("Coordenadas fuera de rango.")
    if args.location_kind == "station" and not args.station_id:
        parser.error("--station-id es obligatorio cuando --location-kind=station.")
    if args.location_kind == "point" and not args.location_id:
        parser.error("--location-id es obligatorio cuando --location-kind=point.")
    reference_id = args.station_id if args.location_kind == "station" else args.location_id
    hourly = ",".join(f"{v}_previous_day{d}" for d in range(1, 8) for v in VARIABLES)
    query = urlencode({"latitude": args.latitude, "longitude": args.longitude, "hourly": hourly,
        "models": args.model, "timezone": "UTC", "past_days": 7, "forecast_days": 1,
        "temperature_unit": "celsius", "wind_speed_unit": "kmh", "precipitation_unit": "mm"})
    request = Request(ENDPOINT + "?" + query, headers={"User-Agent": "LaboratorioDatosMeteorologicos/1.0"})
    try:
        with urlopen(request, timeout=45) as response:
            payload = json.loads(response.read().decode("utf-8"))
        retrieved_at = datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")
        rows = build_records(payload, reference_id, args.latitude, args.longitude, args.model, retrieved_at, args.location_kind, args.location_id)
    except Exception as exc:
        print(f"ERROR: no se pudo recuperar el archivo de pronósticos: {exc}", file=sys.stderr)
        return 2
    document = {"schema_version": "1.0.0", "dataset": "open_meteo_previous_runs",
        "location_reference": {"location_id": reference_id, "location_kind": args.location_kind,
            "station_id": args.station_id, "latitude": args.latitude, "longitude": args.longitude},
        "model": args.model, "retrieved_at": retrieved_at, "record_count": len(rows), "records": rows,
        "warning": "Pronósticos de grilla consultados en coordenadas de estación; no son observaciones. El offset de 1–7 días es una anticipación fija, no el timestamp exacto de inicialización del modelo."}
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(document, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"OK: {len(rows)} registros guardados en {args.output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
