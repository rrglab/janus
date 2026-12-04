from datetime import datetime, timezone, timedelta
import pytest
from valo_janus.contracts import WorldFact, FactKind, EvidenceStanding
from valo_janus.hypotheses import Hypothesis, HypothesisKind
from valo_janus.outcomes import evaluate_outcome, OutcomeVerdict
from valo_janus.store import TemporalFactStore

NOW = datetime(2026, 10, 23, tzinfo=timezone.utc)
HORIZON = NOW + timedelta(days=30)
EVALUATED = HORIZON + timedelta(days=1)

def fact(fid, kind, *, tenant="a", observed=NOW, ingested=NOW, standing=EvidenceStanding.CLAIMED, refs=()):
    return WorldFact(tenant_id=tenant, fact_id=fid, subject_id="entity",
                     kind=kind, predicate="evidence", source_id="registry",
                     observation_id=fid, observed_at=observed, ingested_at=ingested,
                     confidence=0.8, standing=standing, evidence_refs=refs)

def hypothesis():
    return Hypothesis(hypothesis_id="h1", tenant_id="a", subject_id="entity",
                      kind=HypothesisKind.PRE_NEED, proposition="Expected need",
                      generated_at=NOW, horizon_at=HORIZON,
                      supporting_fact_ids=("signal",))

def prepared():
    store = TemporalFactStore()
    store.append(fact("signal", FactKind.ENTITY))
    store.append(fact("result", FactKind.OUTCOME, observed=HORIZON,
                      ingested=HORIZON, standing=EvidenceStanding.CORROBORATED,
                      refs=("receipt:123",)))
    return store

def evaluate(store, **kwargs):
    args=dict(outcome_fact_ids=("result",), evaluated_at=EVALUATED,
              verdict=OutcomeVerdict.CONFIRMED, rationale="Reviewed independent receipt")
    args.update(kwargs)
    return evaluate_outcome(store, hypothesis(), **args)

def test_evaluated_outcome_requires_evidence_and_horizon():
    result=evaluate(prepared())
    assert result.evidence_valid and result.verdict == OutcomeVerdict.CONFIRMED

def test_reject_premature_evaluation():
    with pytest.raises(ValueError, match="horizon"):
        evaluate(prepared(), evaluated_at=NOW)

def test_reject_unavailable_outcome():
    with pytest.raises(ValueError, match="missing outcome"):
        evaluate(prepared(), outcome_fact_ids=("missing",))

def test_reject_unattested_outcome():
    store=TemporalFactStore()
    store.append(fact("signal", FactKind.ENTITY))
    store.append(fact("result", FactKind.OUTCOME, observed=HORIZON, ingested=HORIZON))
    with pytest.raises(ValueError, match="evidence reference"):
        evaluate(store)

def test_reject_cross_tenant_outcome():
    store=TemporalFactStore()
    store.append(fact("signal", FactKind.ENTITY))
    store.append(fact("result", FactKind.OUTCOME, tenant="b", observed=HORIZON,
                      ingested=HORIZON, standing=EvidenceStanding.CORROBORATED, refs=("receipt:123",)))
    with pytest.raises(ValueError, match="missing outcome"):
        evaluate(store)

def test_reject_unverified_outcome():
    store=TemporalFactStore()
    store.append(fact("signal", FactKind.ENTITY))
    store.append(fact("result", FactKind.OUTCOME, observed=HORIZON, ingested=HORIZON, refs=("receipt:123",)))
    with pytest.raises(ValueError, match="standing"):
        evaluate(store)
