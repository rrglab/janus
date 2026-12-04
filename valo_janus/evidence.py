"""Validate hypothesis evidence against tenant-scoped historical knowledge."""
from __future__ import annotations

from pydantic import BaseModel, ConfigDict
from .hypotheses import Hypothesis
from .store import TemporalFactStore


class EvidenceAssessment(BaseModel):
    model_config = ConfigDict(frozen=True)
    hypothesis_id: str
    valid: bool
    missing_fact_ids: tuple[str, ...]
    future_fact_ids: tuple[str, ...]
    support_count: int
    opposition_count: int


def assess_evidence(store: TemporalFactStore, hypothesis: Hypothesis) -> EvidenceAssessment:
    """Fail closed for missing/future evidence; no inference of truth or probability."""
    known = {fact.fact_id: fact for fact in store.as_of(
        tenant_id=hypothesis.tenant_id, known_at=hypothesis.generated_at
    )}
    ids = tuple(dict.fromkeys(hypothesis.supporting_fact_ids + hypothesis.opposing_fact_ids))
    missing = tuple(fid for fid in ids if fid not in known)
    # Future observations are not visible as-of the hypothesis generation time.
    # They are classified as unavailable rather than silently admitted.
    return EvidenceAssessment(
        hypothesis_id=hypothesis.hypothesis_id,
        valid=bool(ids) and not missing,
        missing_fact_ids=missing,
        future_fact_ids=(),
        support_count=sum(fid in known for fid in hypothesis.supporting_fact_ids),
        opposition_count=sum(fid in known for fid in hypothesis.opposing_fact_ids),
    )
