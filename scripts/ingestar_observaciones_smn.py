#!/usr/bin/env python3
"""Fetch and normalize the SMN public current-weather station feed."""
from __future__ import annotations

import json
import math
import sys
from datetime import datetime, timezone
from pathlib import Path
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[1]
URL = "https://ws.smn.gob.ar/map_items/weather"
OUTPUT = ROOT / "docs/datos/smn/observaciones-recientes.json"


def parse_updated(value):
    if isinstance(value, str) and not value.strip().replace(".", "", 1).isdigit():
        try:
            parsed = datetime.fromisoformat(value.strip().replace("Z", "+00:00"))
            if parsed.tzinfo is None:
                return None
            return parsed.astimezone(timezone.utc)
        except ValueError:
            return None
    try:
        number = float(value)
    except (TypeError, ValueError):
        return None
    if not math.isfinite(number):
        return None
    if 1_000_000_000 <= number <= 4_102_444_800:
        return datetime.fromtimestamp(number, timezone.utc)
    if 1_000_000_000_000 <= number <= 4_102_444_800_000:
        return datetime.fromtimestamp(number / 1000, timezone.utc)
    return None


def finite(value):
    try:
        number = float(value)
    except (TypeError, ValueError):
        return None
    return number if math.isfinite(number) else None


def normalize(payload, retrieved_at=None):
    from lnm.observations import validate_observation

    retrieved = retrieved_at or datetime.now(timezone.utc)
    retrieved_text = retrieved.astimezone(timezone.utc).isoformat().replace("+00:00", "Z")
    stations = payload if isinstance(payload, list) else []
    records, skipped = [], {"invalid_station": 0, "missing_timestamp": 0}
    station_count = 0
    for station in stations:
        if not isinstance(station, dict):
            skipped["invalid_station"] += 1
            continue
        identifier = station.get("_id", station.get("lid", station.get("fid")))
        lat, lon = finite(station.get("lat")), finite(station.get("lon"))
        observed = parse_updated(station.get("updated"))
        if identifier is None or lat is None or lon is None or not -90 <= lat <= 90 or not -180 <= lon <= 180:
            skipped["invalid_station"] += 1
            continue
        if observed is None:
            skipped["missing_timestamp"] += 1
            continue
        station_count += 1
        weather = station.get("weather") if isinstance(station.get("weather"), dict) else {}
        values = [
            ("air_temperature", weather.get("temp"), "Cel"),
            ("relative_humidity", weather.get("humidity"), "%"),
            ("air_pressure", weather.get("pressure"), "hPa"),
            ("wind_speed", weather.get("wind_speed"), "km/h"),
            ("visibility", weather.get("visibility"), "km"),
        ]
        observed_text = observed.isoformat().replace("+00:00", "Z")
        for variable, raw_value, unit in values:
            value = finite(raw_value)
            if value is None:
                continue
            record = {
                "record_id": f"smn:{identifier}:{variable}:{observed_text}",
                "source_id": "smn",
                "product_id": "map-items-current-weather",
                "variable": variable,
                "value": value,
                "unit": unit,
                "observation_kind": "station_observation",
                "time_start": observed_text,
                "time_end": observed_text,
                "retrieved_at": retrieved_text,
                "spatial_support": "station",
                "location": {
                    "station_id": f"SMN:{identifier}",
                    "latitude": lat,
                    "longitude": lon,
                    "station_name": station.get("name"),
                    "province": station.get("province"),
                },
                "quality": {
                    "flag": "unchecked",
                    "notes": "Reporte actual del endpoint público SMN; el timestamp del proveedor se conserva. No se ejecutó control instrumental independiente.",
                },
                "provenance": {
                    "source_url": URL,
                    "retrieval_method": "SMN public map_items/weather JSON endpoint",
                },
            }
            errors = validate_observation(record)
            if errors:
                raise ValueError(f"SMN {identifier}/{variable}: {'; '.join(errors)}")
            records.append(record)
    return {
        "schema_version": "1.0.0",
        "source_id": "smn",
        "source_url": URL,
        "generated_at_utc": retrieved_text,
        "status": "ok" if records else "no_timestamped_observations",
        "station_count": station_count,
        "record_count": len(records),
        "records": records,
        "skipped": skipped,
        "quality_notice": "Observaciones oficiales reportadas por estaciones SMN; calidad unchecked hasta evaluación independiente. Valores no publicados no se convierten en cero.",
    }


def fetch_payload(timeout=25):
    request = Request(URL, headers={"User-Agent": "LaboratorioDatosMeteorologicos/1.0", "Accept": "application/json"})
    with urlopen(request, timeout=timeout) as response:
        if response.status != 200:
            raise RuntimeError(f"SMN respondió HTTP {response.status}")
        return json.loads(response.read().decode("utf-8"))


def main():
    sys.path.insert(0, str(ROOT / "src"))
    try:
        payload = normalize(fetch_payload())
    except Exception as exc:
        print(f"ERROR: no se pudo actualizar SMN: {exc}", file=sys.stderr)
        return 2
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\\n", encoding="utf-8")
    print(json.dumps({key: payload[key] for key in ("status", "station_count", "record_count", "skipped")}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
