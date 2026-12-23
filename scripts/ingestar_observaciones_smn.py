#!/usr/bin/env python3
"""Fetch and normalize the SMN public current-weather station feed."""
from __future__ import annotations

import json
import math
import sys
import time
import urllib.error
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
        identifier = station.get("_id")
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


def merge_snapshot(previous, incoming):
    """Keep the latest value per station/variable and avoid commits for retrieval-only changes."""
    old_records = previous.get("records", []) if isinstance(previous, dict) else []
    new_records = incoming.get("records", []) if isinstance(incoming, dict) else []
    by_id = {
        row["record_id"]: row
        for row in old_records
        if isinstance(row, dict) and row.get("record_id")
    }
    for row in new_records:
        if isinstance(row, dict) and row.get("record_id"):
            by_id[row["record_id"]] = row
    latest = {}
    for row in by_id.values():
        key = (row.get("location", {}).get("station_id"), row.get("variable"))
        current = latest.get(key)
        if current is None or str(row.get("time_start", "")) >= str(current.get("time_start", "")):
            latest[key] = row
    records = sorted(latest.values(), key=lambda row: (
        str(row.get("location", {}).get("station_id", "")),
        str(row.get("variable", "")),
    ))
    merged = dict(incoming)
    merged["records"] = records
    merged["record_count"] = len(records)
    merged["station_count"] = len({
        row.get("location", {}).get("station_id")
        for row in records
        if row.get("location", {}).get("station_id")
    })

    def signature(rows):
        return [
            (row.get("record_id"), row.get("value"), row.get("unit"), row.get("location"))
            for row in rows
        ]

    if signature(old_records) == signature(records):
        return previous, False
    return merged, True


def fetch_payload(timeout=25, attempts=3, backoff_seconds=2):
    """Fetch the live SMN feed, retrying transient upstream/network failures."""
    request = Request(URL, headers={"User-Agent": "LaboratorioDatosMeteorologicos/1.0", "Accept": "application/json"})
    transient_statuses = {429, 500, 502, 503, 504}
    for attempt in range(max(1, attempts)):
        try:
            with urlopen(request, timeout=timeout) as response:
                if response.status != 200:
                    raise RuntimeError(f"SMN respondió HTTP {response.status}")
                return json.loads(response.read().decode("utf-8"))
        except urllib.error.HTTPError as exc:
            if exc.code not in transient_statuses or attempt + 1 >= max(1, attempts):
                raise
            delay = backoff_seconds * (2 ** attempt)
            print(f"AVISO: SMN respondió HTTP {exc.code}; reintento en {delay}s ({attempt + 1}/{attempts}).", file=sys.stderr)
            time.sleep(delay)
        except (urllib.error.URLError, TimeoutError, ConnectionError) as exc:
            if attempt + 1 >= max(1, attempts):
                raise
            delay = backoff_seconds * (2 ** attempt)
            print(f"AVISO: fallo transitorio de red con SMN ({type(exc).__name__}); reintento en {delay}s ({attempt + 1}/{attempts}).", file=sys.stderr)
            time.sleep(delay)
    raise RuntimeError("No se pudo obtener una respuesta válida del SMN tras varios intentos.")


def main():
    sys.path.insert(0, str(ROOT / "src"))
    try:
        payload = normalize(fetch_payload())
        previous = json.loads(OUTPUT.read_text(encoding="utf-8")) if OUTPUT.exists() else {}
        payload, changed = merge_snapshot(previous, payload)
    except Exception as exc:
        # A transient upstream outage must not erase or invalidate the last known snapshot.
        if OUTPUT.exists():
            try:
                previous = json.loads(OUTPUT.read_text(encoding="utf-8"))
            except (OSError, json.JSONDecodeError):
                previous = None
            if isinstance(previous, dict) and isinstance(previous.get("records"), list) and previous["records"]:
                print(f"AVISO: no se pudo actualizar SMN ({exc}); se conserva el último snapshot válido.", file=sys.stderr)
                print(json.dumps({
                    "status": "stale_preserved",
                    "station_count": previous.get("station_count", 0),
                    "record_count": previous.get("record_count", len(previous["records"]))
                }, ensure_ascii=False))
                return 0
        print(f"ERROR: no se pudo actualizar SMN y no existe un snapshot válido para conservar: {exc}", file=sys.stderr)
        return 2
    if not changed:
        print(json.dumps({"status": "unchanged", "station_count": payload.get("station_count", 0), "record_count": payload.get("record_count", 0)}, ensure_ascii=False))
        return 0
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\\n", encoding="utf-8")
    print(json.dumps({key: payload[key] for key in ("status", "station_count", "record_count", "skipped")}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
