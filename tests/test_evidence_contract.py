from datetime import datetime, timedelta, timezone
import pytest
from valo_janus.contracts import WorldFact, FactKind, EvidenceStanding
from valo_janus.store import TemporalFactStore
from valo_janus.evidence_contract import (
    ClaimKind, EvidenceContract, ClassifiedClaim, assess_claim,
)

NOW = datetime(2026, 12, 6, tzinfo=timezone.utc)
DAY = timedelta(days=1)


def make_fact(fid="f", **overrides):
    data = dict(fact_id=fid, tenant_id="t", subject_id="e", source_id="s",
                kind=FactKind.ENTITY, predicate="reported", observation_id=fid,
                observed_at=NOW-DAY, ingested_at=NOW-DAY,
                confidence=.9, standing=EvidenceStanding.CLAIMED)
    return WorldFact(**(data | overrides))


def contract(**overrides):
    data = dict(contract_id="c", tenant_id="t", input_fact_ids=("f",),
                authoritative_source_ids=("s",), subject_ids=("e",),
                observed_from=NOW-2*DAY, observed_until=NOW, known_at=NOW,
                claim_kinds=tuple(ClaimKind), decision_boundary="analysis only")
    return EvidenceContract(**(data | overrides))


def claim(kind=ClaimKind.SOURCE_FACT, **overrides):
    data = dict(claim_id="p", contract_id="c", kind=kind, statement="reported",
                author_id="a", supporting_fact_ids=("f",))
    return ClassifiedClaim(**(data | overrides))


@pytest.mark.parametrize("kind,treatment", [
    (ClaimKind.SOURCE_FACT, "verify_against_source"),
    (ClaimKind.ANALYST_CONCLUSION, "review_reasoning_and_attribution"),
    (ClaimKind.MODEL_INFERENCE, "hypothesis_only"),
    (ClaimKind.UNSUPPORTED, "exclude_from_factual_output"),
])
def test_ladder_is_not_verification(kind, treatment):
    store = TemporalFactStore()
    store.append(make_fact())
    result = assess_claim(store, contract(), claim(kind))
    assert result.treatment == treatment
    assert result.evidence_standing == (("f", "claimed"),)
    assert not result.boundary_violations
    store.close()


@pytest.mark.parametrize("changes,reason", [
    ({"source_id":"other"}, "source_out_of_scope:f"),
    ({"subject_id":"other"}, "entity_out_of_scope:f"),
    ({"object_id":"other"}, "entity_out_of_scope:f"),
    ({"observed_at":NOW}, "time_out_of_scope:f"),
    ({"ingested_at":NOW+DAY}, "input_unavailable:f"),
    ({"tenant_id":"other"}, "input_unavailable:f"),
])
def test_scope(changes, reason):
    store = TemporalFactStore()
    store.append(make_fact(**changes))
    result = assess_claim(store, contract(), claim())
    assert reason in result.boundary_violations
    assert result.treatment == "outside_contract"
    store.close()


def test_no_evidence_is_not_counterevidence():
    store = TemporalFactStore()
    result = assess_claim(store, contract(), claim(ClaimKind.MODEL_INFERENCE,
                          supporting_fact_ids=(), missing_information=("unavailable",)))
    assert result.treatment == "hypothesis_only"
    assert result.evidence_standing == ()
    store.close()


def test_claim_and_contract_boundaries():
    store = TemporalFactStore()
    store.append(make_fact())
    assert assess_claim(store, contract(input_fact_ids=()), claim()).treatment == "outside_contract"
    assert assess_claim(store, contract(claim_kinds=(ClaimKind.MODEL_INFERENCE,)), claim()).treatment == "outside_contract"
    assert assess_claim(store, contract(), claim(contract_id="other")).treatment == "outside_contract"
    with pytest.raises(ValueError):
        claim(supporting_fact_ids=())
    with pytest.raises(ValueError):
        claim(opposing_fact_ids=("f",))
    with pytest.raises(ValueError):
        contract(observed_until=NOW+DAY)
    store.close()


def test_existing_hypothesis_assessment_accepts_contract():
    from valo_janus.evidence import assess_evidence
    from valo_janus.hypotheses import Hypothesis, HypothesisKind
    store = TemporalFactStore()
    store.append(make_fact())
    h = Hypothesis(hypothesis_id="h", tenant_id="t", subject_id="e",
                   kind=HypothesisKind.PRE_NEED, proposition="possible",
                   generated_at=NOW, horizon_at=NOW+DAY, supporting_fact_ids=("f",))
    assert assess_evidence(store,h,contract=contract()).valid
    assert not assess_evidence(store,h,contract=contract(input_fact_ids=())).valid
    assert not assess_evidence(store,h,contract=contract(tenant_id="other")).valid
    assert not assess_evidence(store,h,contract=contract(known_at=NOW+DAY)).valid
    store.close()
