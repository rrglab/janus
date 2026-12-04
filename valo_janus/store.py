"""Append-only SQLite bitemporal fact journal.

Ingested time is when JANUS learned a fact; valid time is when the claim
applies. Neither clock can silently rewrite previously recorded evidence.
"""
from __future__ import annotations
import json
import sqlite3
from datetime import datetime, timezone
from pathlib import Path
from .contracts import WorldFact

class TemporalFactStore:
    def __init__(self, path: str | Path = ":memory:") -> None:
        self.db = sqlite3.connect(str(path))
        self.db.execute("""CREATE TABLE IF NOT EXISTS facts (
            tenant_id TEXT NOT NULL, fact_id TEXT NOT NULL,
            ingested_at TEXT NOT NULL, payload TEXT NOT NULL,
            PRIMARY KEY (tenant_id, fact_id))""")
        self.db.execute("CREATE INDEX IF NOT EXISTS facts_tenant_ingest ON facts(tenant_id, ingested_at)")
        self.db.commit()

    def append(self, fact: WorldFact) -> bool:
        """Idempotent exact replay; conflicting duplicate IDs are rejected."""
        encoded = json.dumps(fact.model_dump(mode="json"), sort_keys=True, separators=(",", ":"))
        existing = self.db.execute("SELECT payload FROM facts WHERE tenant_id=? AND fact_id=?", (fact.tenant_id, fact.fact_id)).fetchone()
        if existing:
            if existing[0] != encoded:
                raise ValueError("conflicting fact_id: append a new fact instead of rewriting history")
            return False
        with self.db:
            self.db.execute("INSERT INTO facts VALUES (?, ?, ?, ?)", (fact.tenant_id, fact.fact_id, fact.ingested_at.astimezone(timezone.utc).isoformat(), encoded))
        return True

    def as_of(self, *, tenant_id: str, known_at: datetime, valid_at: datetime | None = None, subject_id: str | None = None) -> list[WorldFact]:
        """Reconstruct knowledge as of known_at, optionally filter validity at valid_at."""
        if not tenant_id:
            raise ValueError("tenant_id required")
        for instant in (known_at, valid_at):
            if instant is not None and (instant.tzinfo is None or instant.utcoffset() is None):
                raise ValueError("query timestamps must be timezone-aware")
        rows = self.db.execute("SELECT payload FROM facts WHERE tenant_id=? ORDER BY ingested_at, fact_id", (tenant_id,)).fetchall()
        facts = (WorldFact.model_validate_json(row[0]) for row in rows)
        return [fact for fact in facts if fact.ingested_at <= known_at and (valid_at is None or fact.active_at(valid_at)) and (subject_id is None or fact.subject_id == subject_id)]

    def close(self) -> None:
        self.db.close()
