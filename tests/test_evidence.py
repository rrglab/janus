from datetime import datetime, timezone, timedelta
from valo_janus.contracts import WorldFact, FactKind
from valo_janus.evidence import assess_evidence
from valo_janus.hypotheses import Hypothesis, HypothesisKind
from valo_janus.store import TemporalFactStore

NOW = datetime(2026, 10, 23, tzinfo=timezone.utc)

def fact(tenant="a", fact_id="f1", ingested_at=NOW):
    return WorldFact(tenant_id=tenant, fact_id=fact_id, subject_id="entity",
                     kind=FactKind.ENTITY, predicate="observed",
                     source_id="source", observation_id=fact_id,
                     observed_at=NOW, ingested_at=ingested_at, confidence=0.5)

def hypothesis(**kwargs):
    return Hypothesis(hypothesis_id="h1", tenant_id="a", subject_id="entity",
                      kind=HypothesisKind.PRE_NEED, proposition="Need expected",
                      generated_at=NOW + timedelta(days=1),
                      horizon_at=NOW + timedelta(days=30), **kwargs)

def test_known_evidence_passes():
    store = TemporalFactStore()
    store.append(fact())
    result = assess_evidence(store, hypothesis(supporting_fact_ids=("f1",)))
    assert result.valid and result.support_count == 1

def test_missing_evidence_fails_closed():
    result = assess_evidence(TemporalFactStore(), hypothesis(supporting_fact_ids=("missing",)))
    assert not result.valid and result.missing_fact_ids == ("missing",)

def test_cross_tenant_evidence_is_unavailable():
    store = TemporalFactStore()
    store.append(fact(tenant="b"))
    assert not assess_evidence(store, hypothesis(supporting_fact_ids=("f1",))).valid

def test_future_evidence_cannot_validate_past_hypothesis():
    store = TemporalFactStore()
    store.append(fact(ingested_at=NOW + timedelta(days=2)))
    assert not assess_evidence(store, hypothesis(supporting_fact_ids=("f1",))).valid

def test_empty_evidence_is_not_validated():
    assert not assess_evidence(TemporalFactStore(), hypothesis()).valid
