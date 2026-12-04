from datetime import datetime, timezone, timedelta
import pytest
from pydantic import ValidationError
from valo_janus.contracts import WorldFact, FactKind, EvidenceStanding
from valo_janus.graph import TemporalGraph
from valo_janus.hypotheses import Hypothesis, HypothesisKind
from valo_janus.store import TemporalFactStore

NOW = datetime(2026, 10, 23, tzinfo=timezone.utc)

def relationship(tenant="a", fid="edge1", subject="org1", obj="org2", valid_from=None):
    return WorldFact(tenant_id=tenant, fact_id=fid, subject_id=subject, object_id=obj, kind=FactKind.RELATIONSHIP, predicate="owns", source_id="register", observation_id=fid, observed_at=NOW, ingested_at=NOW, confidence=0.7, standing=EvidenceStanding.CLAIMED, valid_from=valid_from)

def hypothesis(kind=HypothesisKind.PRE_NEED, **kwargs):
    return Hypothesis(hypothesis_id="h1", tenant_id="a", subject_id="org1", kind=kind, proposition="Capacity shortage likely", generated_at=NOW, horizon_at=NOW+timedelta(days=30), supporting_fact_ids=("edge1",), **kwargs)

def test_graph_retains_provenance_and_direction():
    store=TemporalFactStore()
    store.append(relationship())
    graph=TemporalGraph(store)
    edge=graph.relationships(tenant_id="a", known_at=NOW)[0]
    assert (edge.subject_id, edge.object_id, edge.source_id, edge.standing)==("org1","org2","register","claimed")
    assert graph.neighbors(tenant_id="a", entity_id="org2", known_at=NOW)=={"org1"}

def test_graph_respects_tenant_and_valid_time():
    store=TemporalFactStore()
    store.append(relationship(valid_from=NOW+timedelta(days=2)))
    store.append(relationship(tenant="b", fid="edge2"))
    graph=TemporalGraph(store)
    assert graph.relationships(tenant_id="a", known_at=NOW, valid_at=NOW)==[]
    assert len(graph.relationships(tenant_id="a", known_at=NOW, valid_at=NOW+timedelta(days=3)))==1
    assert len(graph.relationships(tenant_id="b", known_at=NOW))==1

def test_need_hypothesis_is_unevaluated():
    h=hypothesis(opposing_fact_ids=("counter1",))
    assert h.probability is None and h.evaluation_status=="unevaluated"

def test_should_requires_intervention():
    with pytest.raises(ValidationError): hypothesis(HypothesisKind.PRE_SHOULD)
    assert hypothesis(HypothesisKind.PRE_SHOULD, intervention="Evaluate substation expansion").intervention

def test_reject_unsupported_certainty_and_conflicting_evidence():
    with pytest.raises(ValidationError): hypothesis(probability=0.95)
    with pytest.raises(ValidationError): hypothesis(opposing_fact_ids=("edge1",))
