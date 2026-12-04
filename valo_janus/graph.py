"""Evidence-preserving temporal relationship queries; no inferred identity merges."""
from __future__ import annotations
from datetime import datetime
from pydantic import BaseModel, ConfigDict, Field
from .contracts import FactKind, WorldFact
from .store import TemporalFactStore

class Relationship(BaseModel):
    model_config = ConfigDict(frozen=True)
    subject_id: str
    predicate: str
    object_id: str
    fact_id: str
    source_id: str
    standing: str
    confidence: float = Field(ge=0, le=1)

class TemporalGraph:
    def __init__(self, store: TemporalFactStore):
        self.store = store

    def relationships(self, *, tenant_id: str, known_at: datetime, valid_at: datetime | None = None, entity_id: str | None = None) -> list[Relationship]:
        facts = self.store.as_of(tenant_id=tenant_id, known_at=known_at, valid_at=valid_at)
        edges = [Relationship(subject_id=f.subject_id, predicate=f.predicate, object_id=f.object_id,
                              fact_id=f.fact_id, source_id=f.source_id, standing=f.standing.value,
                              confidence=f.confidence) for f in facts if f.kind == FactKind.RELATIONSHIP and f.object_id]
        return [edge for edge in edges if entity_id is None or entity_id in (edge.subject_id, edge.object_id)]

    def neighbors(self, *, tenant_id: str, entity_id: str, known_at: datetime, valid_at: datetime | None = None) -> set[str]:
        return {edge.object_id if edge.subject_id == entity_id else edge.subject_id for edge in self.relationships(tenant_id=tenant_id, entity_id=entity_id, known_at=known_at, valid_at=valid_at)}
