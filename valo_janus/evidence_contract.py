"""Bounded epistemic use of existing JANUS facts, not a truth or authority gate.

Adapted from Chaganti, Financial Crime Compliance AI Handbook, §§2.2, 6.2.
Claim category and existing EvidenceStanding are independent axes.
"""
from datetime import datetime
from enum import Enum
from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator
from .store import TemporalFactStore


class ClaimKind(str, Enum):
    SOURCE_FACT = "source_fact"
    ANALYST_CONCLUSION = "analyst_conclusion"
    MODEL_INFERENCE = "model_inference"
    UNSUPPORTED = "unsupported"


class EvidenceContract(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")
    contract_id: str = Field(min_length=1)
    tenant_id: str = Field(min_length=1)
    input_fact_ids: tuple[str, ...]
    authoritative_source_ids: tuple[str, ...]
    subject_ids: tuple[str, ...]
    observed_from: datetime
    observed_until: datetime
    known_at: datetime
    claim_kinds: tuple[ClaimKind, ...]
    decision_boundary: str = Field(min_length=1)

    @field_validator("observed_from", "observed_until", "known_at")
    @classmethod
    def aware(cls, value):
        if value.tzinfo is None or value.utcoffset() is None:
            raise ValueError("timezone required")
        return value

    @model_validator(mode="after")
    def bounds(self):
        if self.observed_from >= self.observed_until or self.observed_until > self.known_at:
            raise ValueError("invalid evidence time boundary")
        for values in (self.input_fact_ids, self.authoritative_source_ids,
                       self.subject_ids, self.claim_kinds):
            if len(set(values)) != len(values) or any(not str(v).strip() for v in values):
                raise ValueError("duplicate or empty boundary entry")
        if not self.decision_boundary.strip():
            raise ValueError("decision boundary required")
        return self


class ClassifiedClaim(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")
    claim_id: str = Field(min_length=1)
    contract_id: str = Field(min_length=1)
    kind: ClaimKind
    statement: str = Field(min_length=1)
    author_id: str = Field(min_length=1)
    supporting_fact_ids: tuple[str, ...] = ()
    opposing_fact_ids: tuple[str, ...] = ()
    missing_information: tuple[str, ...] = ()

    @model_validator(mode="after")
    def distinguish(self):
        if not self.statement.strip() or not self.author_id.strip():
            raise ValueError("statement and author required")
        if set(self.supporting_fact_ids) & set(self.opposing_fact_ids):
            raise ValueError("conflicting evidence roles")
        if self.kind in (ClaimKind.SOURCE_FACT, ClaimKind.ANALYST_CONCLUSION) and not self.supporting_fact_ids:
            raise ValueError("source reference required")
        return self


class ClaimAssessment(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")
    claim_id: str
    contract_id: str
    boundary_violations: tuple[str, ...]
    evidence_standing: tuple[tuple[str, str], ...]
    treatment: str


def assess_claim(store: TemporalFactStore, contract: EvidenceContract,
                 claim: ClassifiedClaim) -> ClaimAssessment:
    """Check references against the explicit snapshot; never verify entailment.

    The caller must authenticate the contract and actor separately. A passing
    reference check cannot turn a source statement into a verified fact.
    """
    violations = []
    if claim.contract_id != contract.contract_id:
        violations.append("contract_mismatch")
    if claim.kind not in contract.claim_kinds:
        violations.append("claim_kind_out_of_scope")
    known = {f.fact_id: f for f in store.as_of(
        tenant_id=contract.tenant_id, known_at=contract.known_at)}
    standing = []
    for fid in dict.fromkeys(claim.supporting_fact_ids + claim.opposing_fact_ids):
        f = known.get(fid)
        if fid not in contract.input_fact_ids or f is None:
            violations.append(f"input_unavailable:{fid}")
            continue
        if f.source_id not in contract.authoritative_source_ids:
            violations.append(f"source_out_of_scope:{fid}")
        if f.subject_id not in contract.subject_ids or (
                f.object_id is not None and f.object_id not in contract.subject_ids):
            violations.append(f"entity_out_of_scope:{fid}")
        if not contract.observed_from <= f.observed_at < contract.observed_until:
            violations.append(f"time_out_of_scope:{fid}")
        standing.append((fid, f.standing.value))
    treatment = {
        ClaimKind.SOURCE_FACT: "verify_against_source",
        ClaimKind.ANALYST_CONCLUSION: "review_reasoning_and_attribution",
        ClaimKind.MODEL_INFERENCE: "hypothesis_only",
        ClaimKind.UNSUPPORTED: "exclude_from_factual_output",
    }[claim.kind]
    if violations:
        treatment = "outside_contract"
    return ClaimAssessment(claim_id=claim.claim_id, contract_id=contract.contract_id,
                           boundary_violations=tuple(violations),
                           evidence_standing=tuple(standing), treatment=treatment)
