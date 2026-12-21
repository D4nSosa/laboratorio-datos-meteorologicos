#!/usr/bin/env python3
"""Actualiza el catálogo público de estaciones y series disponibles en INTA-SIGA.

La fuente y el mecanismo se basan en el paquete oficial/publicado siga de INTA.
El catálogo no afirma que las series sean tiempo real: conserva el rango de fechas
declarado por SIGA y deja la cadencia como no evaluada.
"""
from __future__ import annotations

import json
import re
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urljoin, urlparse

ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "docs/datos/siga/estaciones.json"
BASE = "https://siga.inta.gob.ar/"
URLSERVER = urljoin(BASE, "js/urlserver.js")
USER_AGENT = "LaboratorioMeteorologico/1.0 (+https://github.com/D4nSosa/laboratorio-datos-meteorologicos)"


def extract_catalog_url(script_text: str) -> str:
    match = re.search(r"var\s+URL_MYSQL_ESTACION\s*=\s*(['\"])(.*?)\1", script_text, re.S)
    if not match:
        raise ValueError("No se encontró URL_MYSQL_ESTACION en urlserver.js")
    candidate = urljoin(BASE, match.group(2).strip())
    parsed = urlparse(candidate)
    if parsed.scheme not in {"http", "https"} or parsed.hostname not in {"siga.inta.gob.ar"}:
        raise ValueError("El catálogo SIGA resolvió a un host no permitido")
    return candidate


def normalize_station(raw: dict) -> dict:
    station_id = raw.get("idInterno")
    if station_id is None or not str(station_id).strip():
        raise ValueError("Estación SIGA sin idInterno")
    def number(value):
        try:
            return float(value) if value not in (None, "") else None
        except (TypeError, ValueError):
            return None
    return {
        "network_id": "inta_siga",
        "provider": "INTA",
        "station_id": str(station_id),
        "name": raw.get("nombre"),
        "station_type": raw.get("tipo"),
        "locality": raw.get("localidad"),
        "province": raw.get("provincia"),
        "latitude": number(raw.get("latitud")),
        "longitude": number(raw.get("longitud")),
        "elevation_m": number(raw.get("altura")),
        "location": raw.get("ubicacion"),
        "series_start_date": raw.get("minimoDiario"),
        "series_end_date": raw.get("maximoDiario"),
        "series_download_url": f"http://siga.inta.gob.ar/document/series/{station_id}.xls",
        "observation_cadence": "not_assessed",
        "near_real_time_status": "not_verified"
    }


def fetch(url: str, timeout=30) -> bytes:
    request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT, "Accept": "application/json,text/javascript,*/*"})
    with urllib.request.urlopen(request, timeout=timeout) as response:
        return response.read(10_000_001)


def build_catalog(script_text: str, station_payload: bytes, generated_at=None):
    catalog_url = extract_catalog_url(script_text)
    decoded = json.loads(station_payload.decode("utf-8-sig"))
    if isinstance(decoded, dict):
        decoded = decoded.get("stations") or decoded.get("data") or decoded.get("estaciones")
    if not isinstance(decoded, list):
        raise ValueError("La respuesta del catálogo SIGA no es una lista de estaciones")
    stations = [normalize_station(item) for item in decoded if isinstance(item, dict)]
    if not stations:
        raise ValueError("El catálogo SIGA no contiene estaciones normalizables")
    stations.sort(key=lambda item: (item["province"] or "", item["name"] or "", item["station_id"]))
    return {
        "schema_version": "1.0.0",
        "dataset": "INTA-SIGA station metadata catalogue",
        "provider": "Instituto Nacional de Tecnología Agropecuaria",
        "generated_at_utc": (generated_at or datetime.now(timezone.utc)).isoformat().replace("+00:00", "Z"),
        "catalog_source_url": catalog_url,
        "discovery_source_url": URLSERVER,
        "station_count": len(stations),
        "limitations": [
            "Este catálogo describe metadatos y rangos de series, no disponibilidad en tiempo real.",
            "La fecha final de una serie no se interpreta como última transmisión actual sin una verificación independiente.",
            "La cadencia debe calcularse a partir de los timestamps de cada serie descargada.",
            "La atribución institucional es INTA-SIGA; la estación puede tener operador local o red asociada."
        ],
        "stations": stations
    }


def main():
    script = fetch(URLSERVER).decode("utf-8", errors="replace")
    catalog_url = extract_catalog_url(script)
    payload = fetch(catalog_url)
    result = build_catalog(script, payload)
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    temporary = OUTPUT.with_suffix(".json.tmp")
    temporary.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    temporary.replace(OUTPUT)
    print(json.dumps({"station_count": result["station_count"], "generated_at_utc": result["generated_at_utc"]}))


if __name__ == "__main__":
    main()
