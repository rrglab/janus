"""Versioned temporal facts; observations are not authorizations or verified truths."""
from __future__ import annotations
from datetime import datetime, timezone
from enum import Enum
from typing import Any
from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

class FactKind(str, Enum):
    ENTITY = "entity"
    RELATIONSHIP = "relationship"
    MOVEMENT = "movement"
    PUBLIC_STATEMENT = "public_statement"
    POLICY_EVENT = "policy_event"
    CAPITAL_FLOW = "capital_flow"
    PROCESS_EVENT = "process_event"
    OUTCOME = "outcome"

class EvidenceStanding(str, Enum):
    OBSERVED = "observed"
    CLAIMED = "claimed"
    CORROBORATED = "corroborated"
    DISPUTED = "disputed"

class WorldFact(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)
    schema_version: str = "1.0"
    tenant_id: str = Field(min_length=1)
    fact_id: str = Field(min_length=1)
    subject_id: str = Field(min_length=1)
    kind: FactKind
    predicate: str = Field(min_length=1)
    object_id: str | None = None
    attributes: dict[str, Any] = Field(default_factory=dict)
    source_id: str = Field(min_length=1)
    source_url: str | None = None
    observation_id: str = Field(min_length=1)
    observed_at: datetime
    ingested_at: datetime
    valid_from: datetime | None = None
    valid_until: datetime | None = None
    standing: EvidenceStanding = EvidenceStanding.CLAIMED
    confidence: float = Field(ge=0, le=1)
    evidence_refs: tuple[str, ...] = ()
    jurisdiction: str | None = None
    license_id: str | None = None

    @field_validator("observed_at", "ingested_at", "valid_from", "valid_until")
    @classmethod
    def require_timezone(cls, value: datetime | None) -> datetime | None:
        if value is not None and (value.tzinfo is None or value.utcoffset() is None):
            raise ValueError("temporal facts require timezone-aware timestamps")
        return value

    @model_validator(mode="after")
    def check_interval(self) -> "WorldFact":
        if self.valid_from and self.valid_until and self.valid_until <= self.valid_from:
            raise ValueError("valid_until must be after valid_from")
        if self.schema_version != "1.0":
            raise ValueError("unsupported schema version")
        return self

    def active_at(self, instant: datetime) -> bool:
        if instant.tzinfo is None or instant.utcoffset() is None:
            raise ValueError("instant must be timezone-aware")
        return (self.valid_from is None or self.valid_from <= instant) and (self.valid_until is None or instant < self.valid_until)
