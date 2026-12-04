"""Read-only observation adapter.

Observations do not grant permission to perform effects.
"""
from __future__ import annotations
from datetime import datetime
from typing import Any, Mapping
from .contracts import WorldFact, FactKind, EvidenceStanding

_KINDS = {
    "regulatory_change": FactKind.POLICY_EVENT,
    "funding": FactKind.CAPITAL_FLOW,
    "public_statement": FactKind.PUBLIC_STATEMENT,
    "relocation": FactKind.MOVEMENT,
    "company_update": FactKind.ENTITY,
}

def _timestamp(value: Any) -> datetime:
    parsed = value if isinstance(value, datetime) else datetime.fromisoformat(value.replace("Z", "+00:00"))
    if parsed.tzinfo is None or parsed.utcoffset() is None:
        raise ValueError("timestamps must include timezone")
    return parsed

def from_baro_record(record: Mapping[str, Any]) -> WorldFact:
    """Consume a serialized BARO observation, retaining claim standing."""
    payload = record.get("payload") or {}
    if not isinstance(payload, dict):
        raise ValueError("BARO payload must be a mapping")
    kind = str(record["signal_type"])
    return WorldFact(
        tenant_id=record["tenant_id"],
        fact_id=f"baro:{record['observation_id']}",
        subject_id=record["entity"],
        kind=_KINDS.get(kind, FactKind.PROCESS_EVENT),
        predicate=kind,
        object_id=payload.get("object_id"),
        attributes={"title": record.get("title", ""), "tags": record.get("tags", [])},
        source_id=record["source_id"],
        source_url=record.get("url"),
        observation_id=record["observation_id"],
        observed_at=_timestamp(record["observed_at"]),
        ingested_at=_timestamp(record["received_at"]),
        standing=EvidenceStanding.CLAIMED,
        confidence=record.get("confidence", 0),
        evidence_refs=(record["url"],) if record.get("url") else (),
    )
