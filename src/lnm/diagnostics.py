"""Conservative evidence screening for phenomenon records.

This module never confirms a meteorological event. It only checks whether submitted
evidence types are part of the phenomenon vocabulary and reports review requirements.
"""
from __future__ import annotations

from typing import Any

from .catalog import phenomenon_ids


def evaluate_evidence(phenomenon_catalog: Any, phenomenon_id: str, evidence: Any) -> dict:
    if phenomenon_id not in phenomenon_ids(phenomenon_catalog):
        return {
            "phenomenon": phenomenon_id,
            "screening_status": "unknown_phenomenon",
            "accepted_evidence": [],
            "unrecognized_evidence": [],
            "automatic_confirmation": False,
            "review_required": True,
        }

    phenomenon = None
    for group in phenomenon_catalog.get("groups", []):
        if not isinstance(group, dict):
            continue
        for item in group.get("phenomena", []):
            if isinstance(item, dict) and item.get("id") == phenomenon_id:
                phenomenon = item
                break
        if phenomenon:
            break

    allowed = set(phenomenon.get("evidence", [])) if phenomenon else set()
    supplied = evidence if isinstance(evidence, list) else []
    accepted, unrecognized = [], []
    for item in supplied:
        if not isinstance(item, dict):
            unrecognized.append({"reason": "evidence_record_not_object"})
            continue
        evidence_type = item.get("type")
        if isinstance(evidence_type, str) and evidence_type in allowed:
            accepted.append({
                "type": evidence_type,
                "source": item.get("source"),
                "observed_at": item.get("observed_at"),
            })
        else:
            unrecognized.append({
                "type": evidence_type if isinstance(evidence_type, str) else None,
                "reason": "type_not_registered_for_phenomenon",
            })

    return {
        "phenomenon": phenomenon_id,
        "screening_status": "evidence_available_for_review" if accepted else "insufficient_evidence",
        "accepted_evidence": accepted,
        "unrecognized_evidence": unrecognized,
        "automatic_confirmation": False,
        "review_required": True,
        "caution": phenomenon.get("caution") if phenomenon else None,
    }
