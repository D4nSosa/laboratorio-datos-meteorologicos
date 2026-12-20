#!/usr/bin/env python3
"""Ingesta reproducible de alertas CAP oficiales del SMN.

No genera alertas propias: conserva los documentos oficiales y sus revisiones.
"""
from __future__ import annotations

import hashlib
from html.parser import HTMLParser
import json
import os
import tempfile
from concurrent.futures import ThreadPoolExecutor, as_completed
import urllib.request
from urllib.parse import urljoin, urlparse
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
PUBLIC_DIR = ROOT / "docs" / "datos" / "alertas"
ARCHIVE_DIR = PUBLIC_DIR / "historico"
FEEDS = {
    "alertas": "https://ssl.smn.gob.ar/CAP/AR.php",
    "avisos_corto_plazo": "https://ssl.smn.gob.ar/feeds/CAP/avisocortoplazo/rss_acpCAP.xml",
}
CAP_NS = {"cap": "urn:oasis:names:tc:emergency:cap:1.2"}
USER_AGENT = "LaboratorioDatosMeteorologicos/1.0 (+https://github.com/D4nSosa/laboratorio-datos-meteorologicos)"


def fetch(url: str, timeout: int = 35) -> bytes:
    request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(request, timeout=timeout) as response:
        return response.read()


def child_text(node: ET.Element, name: str) -> str | None:
    child = node.find(f"cap:{name}", CAP_NS)
    if child is None:
        child = node.find(name)
    if child is None or child.text is None:
        return None
    return child.text.strip() or None


def parse_cap(xml_bytes: bytes, cap_url: str, feed_type: str, fetched_at: str) -> dict[str, Any]:
    root = ET.fromstring(xml_bytes)
    infos = root.findall("cap:info", CAP_NS)
    if not infos:
        infos = [root]
    info_blocks = []
    for info in infos:
        areas = []
        for area in info.findall("cap:area", CAP_NS):
            areas.append({
                "description": child_text(area, "areaDesc"),
                "polygon": [v.text.strip() for v in area.findall("cap:polygon", CAP_NS) if v.text],
                "circle": [v.text.strip() for v in area.findall("cap:circle", CAP_NS) if v.text],
                "geocodes": [
                    {"name": child_text(g, "valueName"), "value": child_text(g, "value")}
                    for g in area.findall("cap:geocode", CAP_NS)
                ],
            })
        info_blocks.append({
            "language": child_text(info, "language"),
            "category": [v.text.strip() for v in info.findall("cap:category", CAP_NS) if v.text],
            "event": child_text(info, "event"),
            "response_type": [v.text.strip() for v in info.findall("cap:responseType", CAP_NS) if v.text],
            "urgency": child_text(info, "urgency"),
            "severity": child_text(info, "severity"),
            "certainty": child_text(info, "certainty"),
            "effective": child_text(info, "effective"),
            "onset": child_text(info, "onset"),
            "expires": child_text(info, "expires"),
            "sender_name": child_text(info, "senderName"),
            "headline": child_text(info, "headline"),
            "description": child_text(info, "description"),
            "instruction": child_text(info, "instruction"),
            "web": child_text(info, "web"),
            "areas": areas,
        })
    record = {
        "identifier": child_text(root, "identifier"),
        "sender": child_text(root, "sender"),
        "sent": child_text(root, "sent"),
        "status": child_text(root, "status"),
        "message_type": child_text(root, "msgType"),
        "scope": child_text(root, "scope"),
        "references": child_text(root, "references"),
        "feed_type": feed_type,
        "cap_url": cap_url,
        "fetched_at": fetched_at,
        "info": info_blocks,
    }
    canonical_record = {key: value for key, value in record.items() if key != "fetched_at"}
    canonical = json.dumps(canonical_record, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    record["content_hash"] = hashlib.sha256(canonical.encode("utf-8")).hexdigest()
    return record


def rss_items(xml_bytes: bytes, base_url: str) -> list[tuple[str, str]]:
    root = ET.fromstring(xml_bytes)
    items = root.findall(".//item")
    if not items:
        items = root.findall(".//{http://www.w3.org/2005/Atom}entry")
    result = []
    for item in items:
        link = item.findtext("link")
        if not link:
            atom_link = item.find("{http://www.w3.org/2005/Atom}link")
            link = atom_link.get("href") if atom_link is not None else None
        title = item.findtext("title") or item.findtext("{http://www.w3.org/2005/Atom}title") or ""
        if link:
            resolved = urljoin(base_url, link.strip())
            if urlparse(resolved).scheme == "https":
                result.append((title.strip(), resolved))
    return result


class CapIndexParser(HTMLParser):
    """Extract official XML CAP links from the SMN public alert index."""
    def __init__(self) -> None:
        super().__init__()
        self.current_href: str | None = None
        self.current_text: list[str] = []
        self.links: list[tuple[str, str]] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag.lower() == "a":
            self.current_href = dict(attrs).get("href")
            self.current_text = []

    def handle_data(self, data: str) -> None:
        if self.current_href is not None:
            self.current_text.append(data)

    def handle_endtag(self, tag: str) -> None:
        if tag.lower() != "a" or self.current_href is None:
            return
        title = " ".join("".join(self.current_text).split())
        if "xml cap" in title.lower() or self.current_href.lower().endswith((".xml", ".cap")):
            self.links.append((title or "Documento CAP oficial", self.current_href))
        self.current_href = None
        self.current_text = []


def cap_index_items(html_bytes: bytes, base_url: str) -> list[tuple[str, str]]:
    parser = CapIndexParser()
    parser.feed(html_bytes.decode("utf-8", errors="replace"))
    found = []
    seen = set()
    for title, href in parser.links:
        resolved = urljoin(base_url, href)
        if urlparse(resolved).scheme == "https" and resolved not in seen:
            found.append((title, resolved))
            seen.add(resolved)
    return found


def parse_time(value: str | None) -> datetime | None:
    if not value:
        return None
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
        if parsed.tzinfo is None:
            parsed = parsed.replace(tzinfo=timezone.utc)
        return parsed.astimezone(timezone.utc)
    except ValueError:
        return None


def flatten(record: dict[str, Any]) -> dict[str, Any]:
    info = record["info"][0] if record.get("info") else {}
    areas = info.get("areas", [])
    return {
        "identifier": record.get("identifier"),
        "sender": record.get("sender"),
        "sent": record.get("sent"),
        "status": record.get("status"),
        "message_type": record.get("message_type"),
        "feed_type": record.get("feed_type"),
        "event": info.get("event"),
        "headline": info.get("headline"),
        "description": info.get("description"),
        "instruction": info.get("instruction"),
        "severity": info.get("severity"),
        "urgency": info.get("urgency"),
        "certainty": info.get("certainty"),
        "effective": info.get("effective"),
        "onset": info.get("onset"),
        "expires": info.get("expires"),
        "areas": areas,
        "area_descriptions": [a.get("description") for a in areas if a.get("description")],
        "cap_url": record.get("cap_url"),
        "content_hash": record.get("content_hash"),
    }


def atomic_json(path: Path, payload: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile("w", encoding="utf-8", dir=path.parent, delete=False) as handle:
        json.dump(payload, handle, ensure_ascii=False, indent=2)
        handle.write("\n")
        temp_name = handle.name
    os.replace(temp_name, path)


def referenced_messages(records: list[dict[str, Any]]) -> set[tuple[str, str, str]]:
    """Return CAP messages superseded or cancelled by later Update/Cancel documents."""
    referenced: set[tuple[str, str, str]] = set()
    for record in records:
        message_type = (record.get("message_type") or "").lower()
        if message_type not in {"update", "cancel"}:
            continue
        for reference in (record.get("references") or "").split():
            parts = reference.split(",", 2)
            if len(parts) == 3:
                referenced.add((parts[0].strip(), parts[1].strip(), parts[2].strip()))
    return referenced


def main() -> int:
    now = datetime.now(timezone.utc)
    fetched_at = now.isoformat(timespec="seconds").replace("+00:00", "Z")
    records: list[dict[str, Any]] = []
    errors: list[dict[str, str]] = []
    items_to_fetch: list[tuple[str, str, str]] = []
    seen_urls: set[str] = set()
    for feed_type, feed_url in FEEDS.items():
        try:
            feed = fetch(feed_url)
            items = cap_index_items(feed, feed_url) if feed_type == "alertas" else rss_items(feed, feed_url)
            for title, cap_url in items:
                if cap_url not in seen_urls:
                    items_to_fetch.append((feed_type, title, cap_url))
                    seen_urls.add(cap_url)
        except Exception as exc:
            errors.append({"feed": feed_type, "url": feed_url, "error": str(exc)})

    def fetch_cap(item: tuple[str, str, str]) -> dict[str, Any]:
        feed_type, _title, cap_url = item
        return parse_cap(fetch(cap_url, timeout=15), cap_url, feed_type, fetched_at)

    with ThreadPoolExecutor(max_workers=8) as executor:
        futures = {executor.submit(fetch_cap, item): item for item in items_to_fetch}
        for future in as_completed(futures):
            feed_type, title, cap_url = futures[future]
            try:
                records.append(future.result())
            except Exception as exc:  # preserve source-level visibility if one CAP document fails
                errors.append({"feed": feed_type, "title": title, "url": cap_url, "error": str(exc)})

    # Keep every distinct official revision; never deduplicate only by title.
    month_path = ARCHIVE_DIR / f"{now:%Y-%m}.json"
    previous = json.loads(month_path.read_text(encoding="utf-8")) if month_path.exists() else {
        "schema_version": "1.0.0", "month": f"{now:%Y-%m}", "records": []
    }
    known = {(r.get("identifier"), r.get("sent"), r.get("content_hash")) for r in previous["records"]}
    added = 0
    for record in records:
        key = (record.get("identifier"), record.get("sent"), record.get("content_hash"))
        if key not in known:
            previous["records"].append(record)
            known.add(key)
            added += 1
    previous["records"].sort(key=lambda r: (r.get("sent") or "", r.get("identifier") or ""))
    atomic_json(month_path, previous)

    current = []
    superseded = referenced_messages(records)
    for record in records:
        flat = flatten(record)
        key = (record.get("sender") or "", record.get("identifier") or "", record.get("sent") or "")
        if key in superseded:
            continue
        if (record.get("status") or "").lower() not in {"actual", "system"}:
            continue
        if (record.get("message_type") or "").lower() not in {"alert", "update"}:
            continue
        expiries = [parse_time(i.get("expires")) for i in record.get("info", [])]
        valid_expiries = [v for v in expiries if v]
        if valid_expiries and max(valid_expiries) < now:
            continue
        if not valid_expiries:
            continue
        flat["active"] = True
        current.append(flat)
    current.sort(key=lambda r: (r.get("severity") or "", r.get("sent") or ""), reverse=True)
    snapshot = {
        "schema_version": "1.0.0",
        "generated_at": fetched_at,
        "source": "Servicio Meteorológico Nacional · CAP/RSS oficial",
        "feeds": FEEDS,
        "status": "unavailable" if not records and errors else ("partial" if errors else "ok"),
        "last_checked_at": fetched_at,
        "errors": errors,
        "active_count": len(current),
        "alerts": current,
    }
    archive_index = []
    for archive_file in sorted(ARCHIVE_DIR.glob("????-??.json")):
        try:
            archive_data = json.loads(archive_file.read_text(encoding="utf-8"))
            archive_index.append({
                "month": archive_file.stem,
                "record_count": len(archive_data.get("records", [])),
                "path": f"historico/{archive_file.name}",
            })
        except (OSError, json.JSONDecodeError):
            continue
    index_path = ARCHIVE_DIR / "indice.json"
    index_payload = {"schema_version": "1.0.0", "months": archive_index}
    previous_index = json.loads(index_path.read_text(encoding="utf-8")) if index_path.exists() else None
    if not previous_index or previous_index.get("message") or previous_index.get("months") != archive_index:
        index_payload["updated_at"] = fetched_at
        atomic_json(index_path, index_payload)

    snapshot_path = PUBLIC_DIR / "actuales.json"
    previous_snapshot = json.loads(snapshot_path.read_text(encoding="utf-8")) if snapshot_path.exists() else None
    if previous_snapshot:
        comparable_new = {k: v for k, v in snapshot.items() if k not in {"generated_at", "last_checked_at"}}
        comparable_old = {k: v for k, v in previous_snapshot.items() if k not in {"generated_at", "last_checked_at"}}
        if comparable_new == comparable_old:
            previous_checked = parse_time(previous_snapshot.get("last_checked_at") or previous_snapshot.get("generated_at"))
            should_refresh_check_time = previous_checked is None or (now - previous_checked).total_seconds() >= 3600
            if should_refresh_check_time:
                snapshot["generated_at"] = previous_snapshot.get("generated_at")
                snapshot["last_checked_at"] = fetched_at
            else:
                snapshot = previous_snapshot
        else:
            if snapshot["status"] == "unavailable":
                snapshot["generated_at"] = previous_snapshot.get("generated_at")
            snapshot["last_checked_at"] = fetched_at
    if previous_snapshot != snapshot:
        atomic_json(snapshot_path, snapshot)
    print(f"CAP recuperados: {len(records)} · revisiones nuevas archivadas: {added} · vigentes: {len(current)} · errores: {len(errors)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
