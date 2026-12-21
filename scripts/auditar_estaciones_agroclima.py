#!/usr/bin/env python3
"""Audita disponibilidad y frescura de las fichas públicas AgroClima.

No interpreta una ficha HTTP 200 como estación operativa: exige una marca temporal
de observación y conserva por separado disponibilidad de página, parseo y frescura.
"""
from __future__ import annotations

import argparse
import concurrent.futures
import html
import json
import re
import threading
import time
import urllib.error
import urllib.request
from datetime import datetime, timezone, timedelta
from pathlib import Path
from statistics import median
from urllib.parse import urlparse

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_INVENTORY = ROOT / "docs/datos/agroclima/estaciones.json"
DEFAULT_STATUS = ROOT / "docs/datos/agroclima/estado-operativo.json"
TZ_AR = timezone(timedelta(hours=-3))
REQUEST_LOCK = threading.Lock()
LAST_REQUEST = 0.0
MIN_REQUEST_INTERVAL = 0.20
USER_AGENT = "LaboratorioMeteorologico/1.0 (+https://github.com/D4nSosa/laboratorio-datos-meteorologicos; public data audit)"


def clean_text(value: str) -> str:
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", value or ""))).strip()


def parse_local_datetime(value: str):
    match = re.search(r"(\d{2})-(\d{2})-(\d{4})\s+(\d{2}):(\d{2})", value or "")
    if not match:
        return None
    day, month, year, hour, minute = map(int, match.groups())
    try:
        return datetime(year, month, day, hour, minute, tzinfo=TZ_AR)
    except ValueError:
        return None


def estimate_interval_minutes(times: list[str]):
    values = []
    for value in times:
        match = re.fullmatch(r"(\d{1,2}):(\d{2})", value.strip())
        if match:
            hour, minute = map(int, match.groups())
            values.append(hour * 60 + minute)
    gaps = []
    for left, right in zip(values, values[1:]):
        gap = right - left
        if gap < 0:
            gap += 24 * 60
        if 0 < gap <= 12 * 60:
            gaps.append(gap)
    return round(median(gaps), 1) if gaps else None


def extract_table_sample(page: str):
    for table_match in re.finditer(r"<table\b[^>]*>([\s\S]*?)</table>", page, re.I):
        rows = []
        for row in re.finditer(r"<tr\b[^>]*>([\s\S]*?)</tr>", table_match.group(1), re.I):
            cells = [clean_text(cell) for cell in re.findall(r"<t[dh]\b[^>]*>([\s\S]*?)</t[dh]>", row.group(1), re.I)]
            if cells:
                rows.append(cells)
        header_index = next((i for i, row in enumerate(rows)
            if row and re.search(r"hora", row[0], re.I)
            and any(re.search(r"temperatura", cell, re.I) for cell in row)
            and any(re.search(r"humedad", cell, re.I) for cell in row)), None)
        if header_index is None:
            continue
        times = [row[0] for row in rows[header_index + 1:]
                 if row and re.fullmatch(r"\d{1,2}:\d{2}", row[0].strip())]
        if times:
            return len(times), estimate_interval_minutes(times)
    return 0, None


def classify_freshness(observed_at, now):
    if observed_at is None:
        return "unknown", None
    age = (now.astimezone(timezone.utc) - observed_at.astimezone(timezone.utc)).total_seconds() / 60
    if age < -15:
        return "clock_anomaly", round(age, 1)
    if age <= 120:
        return "fresh", round(max(age, 0), 1)
    if age <= 720:
        return "delayed", round(age, 1)
    return "stale", round(age, 1)



def _parse_numeric_cell(value: str):
    cleaned = re.sub(r"[^0-9, .+\-]", "", value or "").strip().replace(" ", "")
    if not cleaned:
        return None
    if "," in cleaned and "." in cleaned:
        cleaned = cleaned.replace(".", "").replace(",", ".") if cleaned.rfind(",") > cleaned.rfind(".") else cleaned.replace(",", "")
    elif "," in cleaned:
        cleaned = cleaned.replace(",", ".")
    try:
        number = float(cleaned)
    except ValueError:
        return None
    return number if number == number and abs(number) != float("inf") else None


def extract_table_observations(page: str, station: dict, observed_at, checked_at: datetime):
    """Extract numeric values with explicit units from the provider's recent table."""
    for table_match in re.finditer(r"<table\b[^>]*>([\s\S]*?)</table>", page, re.I):
        rows = []
        for row in re.finditer(r"<tr\b[^>]*>([\s\S]*?)</tr>", table_match.group(1), re.I):
            cells = [clean_text(cell) for cell in re.findall(r"<t[dh]\b[^>]*>([\s\S]*?)</t[dh]>", row.group(1), re.I)]
            if cells:
                rows.append(cells)
        header_index = next((i for i, row in enumerate(rows)
            if row and re.search(r"hora", row[0], re.I)
            and any(re.search(r"temperatura", cell, re.I) for cell in row)
            and any(re.search(r"humedad", cell, re.I) for cell in row)), None)
        if header_index is None:
            continue
        headers = [value.lower() for value in rows[header_index]]
        index = {
            "temperature": next((i for i, v in enumerate(headers) if re.search(r"temperatura", v)), -1),
            "humidity": next((i for i, v in enumerate(headers) if re.search(r"humedad", v)), -1),
            "wind": next((i for i, v in enumerate(headers) if re.search(r"viento", v)), -1),
            "rain": next((i for i, v in enumerate(headers) if re.search(r"lluvia|precipitaci[oó]n", v)), -1),
            "pressure": next((i for i, v in enumerate(headers) if re.search(r"presi[oó]n", v)), -1),
            "dew_point": next((i for i, v in enumerate(headers) if re.search(r"roc[ií]o", v)), -1),
            "apparent": next((i for i, v in enumerate(headers) if re.search(r"sensaci[oó]n", v)), -1),
        }
        mapping = {
            "temperature": ("air_temperature", "Cel"),
            "humidity": ("relative_humidity", "%"),
            "wind": ("wind_speed", "km/h"),
            "rain": ("precipitation_amount", "mm"),
            "pressure": ("air_pressure", "hPa"),
            "dew_point": ("dew_point_temperature", "Cel"),
            "apparent": ("apparent_temperature", "Cel"),
        }
        records = []
        for row in rows[header_index + 1:]:
            if not row or not re.fullmatch(r"\d{1,2}:\d{2}", row[0].strip()):
                continue
            timestamp = parse_local_datetime(observed_at.strftime("%d-%m-%Y") + " " + row[0].zfill(5))
            if timestamp is None:
                continue
            timestamp_utc = timestamp.astimezone(timezone.utc).isoformat().replace("+00:00", "Z")
            for field, (variable, unit) in mapping.items():
                column = index[field]
                if column < 0 or column >= len(row):
                    continue
                value = _parse_numeric_cell(row[column])
                if value is None:
                    continue
                records.append({
                    "record_id": f"agroclima:{station['station_id']}:{variable}:{timestamp_utc}",
                    "source_id": "agroclima",
                    "product_id": "public-station-subdaily",
                    "variable": variable,
                    "value": value,
                    "unit": unit,
                    "observation_kind": "station_observation",
                    "time_start": timestamp_utc,
                    "time_end": timestamp_utc,
                    "retrieved_at": checked_at.astimezone(timezone.utc).isoformat().replace("+00:00", "Z"),
                    "spatial_support": "station",
                    "location": {"station_id": str(station["station_id"])},
                    "quality": {"flag": "unchecked", "notes": "Valores parseados de tabla pública; sin control independiente de sensor ni rango meteorológico."},
                    "provenance": {"source_url": station.get("page_url") or f"https://agroclima.com/public/estacion.php?id={station['station_id']}", "retrieval_method": "AgroClima public station HTML table"},
                })
        if records:
            return records
    return []


def parse_station_page(page: str, station: dict, checked_at: datetime):
    plain = clean_text(page)
    heading = clean_text((re.search(r"<h1\b[^>]*>([\s\S]*?)</h1>", page, re.I) or [None, ""])[1])
    location = clean_text((re.search(r"Ubicaci[oó]n\s*:\s*([\s\S]*?)(?:Coordenadas\s*:|Volver al mapa|Ver resumen|$)", plain, re.I) or [None, ""])[1])
    coord_match = re.search(r"Coordenadas\s*:\s*`?\s*(-?\d+(?:\.\d+)?)\s*,\s*(-?\d+(?:\.\d+)?)", plain, re.I)
    latitude = float(coord_match.group(1)) if coord_match else station.get("latitude")
    longitude = float(coord_match.group(2)) if coord_match else station.get("longitude")
    last_match = re.search(r"(?:Último|Ultimo)\s+registro\s+(\d{2}-\d{2}-\d{4}\s+\d{2}:\d{2})", plain, re.I)
    observed_at = parse_local_datetime(last_match.group(1)) if last_match else None
    freshness, age_minutes = classify_freshness(observed_at, checked_at)
    sample_count, interval = extract_table_sample(page)
    canonical_records = extract_table_observations(page, station, observed_at, checked_at) if observed_at else []
    province = None
    if location and " - " in location:
        province = location.rsplit(" - ", 1)[-1].strip() or None
    return {
        "station_id": int(station["station_id"]),
        "provider": "AgroClima",
        "page_reachable": True,
        "page_http_status": 200,
        "station_name_page": heading or None,
        "location_text": location or None,
        "province_text": province,
        "latitude": latitude,
        "longitude": longitude,
        "last_observation_local": observed_at.isoformat() if observed_at else None,
        "last_observation_utc": observed_at.astimezone(timezone.utc).isoformat().replace("+00:00", "Z") if observed_at else None,
        "age_minutes_at_check": age_minutes,
        "freshness_status": freshness,
        "sample_observation_count": sample_count,
        "estimated_sample_interval_minutes": interval,
        "canonical_observations": canonical_records,
        "normalization_status": "timestamp_and_table_detected" if observed_at and sample_count else "page_only_or_partial",
        "operator_attribution": "unverified",
        "checked_at_utc": checked_at.astimezone(timezone.utc).isoformat().replace("+00:00", "Z"),
        "source_url": station.get("page_url")
    }


def fetch_station(station: dict, checked_at: datetime, timeout: int):
    original = station.get("page_url") or f"https://agroclima.com/public/estacion.php?id={station['station_id']}"
    candidates = [original]
    if "/3/public/" in original:
        candidates.append(original.replace("/3/public/", "/public/"))
    elif "/public/" in original:
        candidates.append(original.replace("/public/", "/3/public/"))
    last_error = "request_failed"
    for url in dict.fromkeys(candidates):
        global LAST_REQUEST
        with REQUEST_LOCK:
            wait = MIN_REQUEST_INTERVAL - (time.monotonic() - LAST_REQUEST)
            if wait > 0:
                time.sleep(wait)
            LAST_REQUEST = time.monotonic()
        request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT, "Accept": "text/html"})
        try:
            with urllib.request.urlopen(request, timeout=timeout) as response:
                body = response.read(2_000_001)
                if response.status != 200:
                    last_error = f"http_{response.status}"
                    continue
                if len(body) > 2_000_000:
                    last_error = "html_too_large"
                    continue
                page = body.decode("utf-8", errors="replace")
                if len(page) < 200 or "estacion no encontrada" in page.lower() or "estación inexistente" in page.lower():
                    last_error = "invalid_or_missing_station_page"
                    continue
                result = parse_station_page(page, station, checked_at)
                result["source_url"] = response.geturl()
                return result
        except urllib.error.HTTPError as error:
            last_error = f"http_{error.code}"
        except Exception as error:  # network errors are recorded per station
            last_error = type(error).__name__
    return {
        "station_id": int(station["station_id"]), "provider": "AgroClima",
        "page_reachable": False, "page_http_status": None,
        "freshness_status": "unreachable", "normalization_status": "not_available",
        "error": last_error, "operator_attribution": "unverified",
        "checked_at_utc": checked_at.astimezone(timezone.utc).isoformat().replace("+00:00", "Z"),
        "source_url": original
    }


def write_json(path: Path, payload):
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(path.suffix + ".tmp")
    temporary.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    temporary.replace(path)


def run(inventory_path=DEFAULT_INVENTORY, status_path=DEFAULT_STATUS, workers=3, timeout=15):
    inventory = json.loads(inventory_path.read_text(encoding="utf-8"))
    stations = inventory.get("stations", [])
    checked_at = datetime.now(timezone.utc)
    results = []
    with concurrent.futures.ThreadPoolExecutor(max_workers=max(1, workers)) as executor:
        futures = [executor.submit(fetch_station, station, checked_at, timeout) for station in stations]
        for future in concurrent.futures.as_completed(futures):
            results.append(future.result())
    results.sort(key=lambda item: item["station_id"])
    by_id = {item["station_id"]: item for item in results}
    enriched = []
    for original in stations:
        station = dict(original)
        audit = by_id.get(int(station["station_id"]), {})
        station["network_id"] = "agroclima"
        station["operator_attribution"] = "unverified"
        if audit.get("latitude") is not None:
            station["latitude"] = audit["latitude"]
        if audit.get("longitude") is not None:
            station["longitude"] = audit["longitude"]
        if audit.get("province_text"):
            station["province"] = audit["province_text"]
        if audit.get("location_text"):
            station["location"] = audit["location_text"]
        if audit.get("station_name_page"):
            station["page_name"] = audit["station_name_page"]
            if not station.get("name"):
                station["name"] = audit["station_name_page"]
        if audit.get("last_observation_local"):
            station["last_observation"] = audit["last_observation_local"]
        station["last_audit_at_utc"] = audit.get("checked_at_utc")
        station["availability_status"] = audit.get("freshness_status", "unreachable")
        enriched.append(station)
    counts = {}
    for item in results:
        key = item.get("freshness_status", "unknown")
        counts[key] = counts.get(key, 0) + 1
    reachable = sum(1 for item in results if item.get("page_reachable"))
    if not reachable:
        raise RuntimeError("Ninguna ficha AgroClima pudo verificarse; no se reemplazan los snapshots.")
    inventory["stations"] = enriched
    inventory["station_count"] = len(enriched)
    inventory["metadata_summary"] = {
        "with_name": sum(1 for station in enriched if station.get("name") or station.get("page_name")),
        "with_coordinates": sum(1 for station in enriched if station.get("latitude") is not None and station.get("longitude") is not None),
        "with_last_observation": sum(1 for station in enriched if station.get("last_observation")),
        "with_province": sum(1 for station in enriched if station.get("province")),
    }
    inventory["audited_at_utc"] = checked_at.isoformat().replace("+00:00", "Z")
    inventory["audit_summary"] = {"attempted": len(results), "page_reachable": reachable, "freshness": counts}
    snapshot = {
        "schema_version": "1.0.0",
        "dataset": "AgroClima station page availability and observation freshness audit",
        "generated_at_utc": checked_at.isoformat().replace("+00:00", "Z"),
        "source_inventory_generated_at_utc": inventory.get("generated_at_utc"),
        "source": "https://agroclima.com/3/public/mapa.php",
        "method": "HTTP page check, timestamp extraction and recent table sample inspection; no independent sensor telemetry validation",
        "freshness_thresholds_minutes": {"fresh_max": 120, "delayed_max": 720},
        "summary": {"attempted": len(results), "page_reachable": reachable, "freshness": counts},
        "stations": [
            {key: value for key, value in item.items() if key != "canonical_observations"}
            for item in results
        ]
    }
    observation_records = [
        record for station_result in results
        for record in station_result.get("canonical_observations", [])
    ]
    observation_snapshot = {
        "schema_version": "1.0.0",
        "generated_at_utc": checked_at.isoformat().replace("+00:00", "Z"),
        "source_id": "agroclima",
        "record_count": len(observation_records),
        "records": observation_records,
        "quality_notice": "Los registros quedan unchecked: el parseo estructural no equivale a control de calidad instrumental.",
    }
    write_json(ROOT / "docs/datos/agroclima/observaciones-recientes.json", observation_snapshot)
    write_json(inventory_path, inventory)
    write_json(status_path, snapshot)
    return snapshot


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--workers", type=int, default=3)
    parser.add_argument("--timeout", type=int, default=15)
    args = parser.parse_args()
    result = run(workers=args.workers, timeout=args.timeout)
    print(json.dumps(result["summary"], ensure_ascii=False))
