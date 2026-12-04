"""Prospective hypotheses with explicit evidence and counterevidence.

JANUS outputs candidate intelligence, never action permissions or calibrated forecasts.
"""
from __future__ import annotations
from datetime import datetime
from enum import Enum
from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

class HypothesisKind(str, Enum):
    PRE_NEED = "pre_need"
    PRE_SHOULD = "pre_should"

class Hypothesis(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")
    schema_version: str = "1.0"
    hypothesis_id: str = Field(min_length=1)
    tenant_id: str = Field(min_length=1)
    subject_id: str = Field(min_length=1)
    kind: HypothesisKind
    proposition: str = Field(min_length=1)
    generated_at: datetime
    horizon_at: datetime
    supporting_fact_ids: tuple[str, ...] = ()
    opposing_fact_ids: tuple[str, ...] = ()
    assumptions: tuple[str, ...] = ()
    intervention: str | None = None
    probability: float | None = Field(default=None, ge=0, le=1)
    evaluation_status: str = "unevaluated"

    @field_validator("generated_at", "horizon_at")
    @classmethod
    def aware(cls, v: datetime) -> datetime:
        if v.tzinfo is None or v.utcoffset() is None:
            raise ValueError("timestamps must be timezone-aware")
        return v

    @model_validator(mode="after")
    def validate_hypothesis(self):
        if self.horizon_at <= self.generated_at:
            raise ValueError("horizon must be later than generation")
        if self.kind == HypothesisKind.PRE_SHOULD and not self.intervention:
            raise ValueError("PRE-SHOULD requires a proposed intervention")
        if set(self.supporting_fact_ids) & set(self.opposing_fact_ids):
            raise ValueError("a fact cannot be both supporting and opposing in one hypothesis")
        if self.probability is not None and self.evaluation_status == "unevaluated":
            raise ValueError("unevaluated hypotheses cannot claim calibrated probabilities")
        return self
