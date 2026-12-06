"""Outcome-backed evaluation without claiming causality or calibrated probabilities."""
from __future__ import annotations
from datetime import datetime
from enum import Enum
from pydantic import BaseModel, ConfigDict, Field, model_validator, field_validator
from .hypotheses import Hypothesis
from .store import TemporalFactStore
from .evidence import assess_evidence
from .evidence_contract import EvidenceContract

class OutcomeVerdict(str, Enum):
    CONFIRMED = "confirmed"
    REFUTED = "refuted"
    INCONCLUSIVE = "inconclusive"

class OutcomeAssessment(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")
    hypothesis_id: str
    tenant_id: str
    evaluated_at: datetime
    verdict: OutcomeVerdict
    outcome_fact_ids: tuple[str, ...] = ()
    evidence_valid: bool
    rationale: str = Field(min_length=1)
    @field_validator("evaluated_at")
    @classmethod
    def aware(cls, v: datetime) -> datetime:
        if v.tzinfo is None or v.utcoffset() is None:
            raise ValueError("timezone-aware timestamp required")
        return v

def evaluate_outcome(store: TemporalFactStore, hypothesis: Hypothesis, *,
                     outcome_fact_ids: tuple[str, ...], evaluated_at: datetime,
                     verdict: OutcomeVerdict, rationale: str,
                     contract: EvidenceContract | None = None) -> OutcomeAssessment:
    """Require valid pre-hypothesis evidence and post-horizon attested outcomes.

    The verdict is a reviewer-provided judgement, not model-inferred truth.
    """
    if evaluated_at < hypothesis.horizon_at:
        raise ValueError("cannot evaluate before hypothesis horizon")
    assessment = assess_evidence(store, hypothesis, contract=contract)
    if not assessment.valid:
        raise ValueError("hypothesis evidence is incomplete or unavailable at generation time")
    if not outcome_fact_ids:
        raise ValueError("outcome evidence is required")
    known = {f.fact_id: f for f in store.as_of(tenant_id=hypothesis.tenant_id, known_at=evaluated_at)}
    for fid in outcome_fact_ids:
        fact = known.get(fid)
        if fact is None:
            raise ValueError(f"missing outcome fact: {fid}")
        if fact.kind.value != "outcome":
            raise ValueError(f"fact is not an outcome: {fid}")
        if fact.observed_at < hypothesis.generated_at:
            raise ValueError(f"outcome predates hypothesis: {fid}")
        if not fact.evidence_refs:
            raise ValueError(f"outcome lacks independent evidence reference: {fid}")
        if fact.standing.value not in ("observed", "corroborated"):
            raise ValueError(f"outcome standing insufficient: {fid}")
    return OutcomeAssessment(hypothesis_id=hypothesis.hypothesis_id,
                             tenant_id=hypothesis.tenant_id, evaluated_at=evaluated_at,
                             verdict=verdict, outcome_fact_ids=outcome_fact_ids,
                             evidence_valid=True, rationale=rationale)
