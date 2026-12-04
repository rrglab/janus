from datetime import datetime, timezone, timedelta
import pytest
from valo_janus.bridges import from_baro_record
from valo_janus.store import TemporalFactStore

def fact(tenant="a", id="o1", received="2026-10-23T10:00:00+00:00"):
    return from_baro_record(dict(tenant_id=tenant, observation_id=id, entity="firm", source_id="rss", signal_type="company_update", title="Announcement", observed_at="2026-10-22T09:00:00+00:00", received_at=received, confidence=0.4))

def dt(s): return datetime.fromisoformat(s)

def test_idempotence_and_conflicting_duplicate():
    with_store = TemporalFactStore()
    a = fact()
    assert with_store.append(a) is True
    assert with_store.append(a) is False
    with pytest.raises(ValueError): with_store.append(a.model_copy(update={"confidence": 0.8}))
    assert len(with_store.as_of(tenant_id="a", known_at=dt("2026-10-24T00:00:00+00:00"))) == 1

def test_knowledge_replay_and_tenant_isolation(tmp_path):
    path = tmp_path / "facts.db"
    store = TemporalFactStore(path)
    store.append(fact("a", "o1"))
    store.append(fact("b", "o1"))
    store.append(fact("a", "o2", "2026-10-25T10:00:00+00:00"))
    earlier = store.as_of(tenant_id="a", known_at=dt("2026-10-24T00:00:00+00:00"))
    assert [x.fact_id for x in earlier] == ["baro:o1"]
    assert len(store.as_of(tenant_id="b", known_at=dt("2026-10-26T00:00:00+00:00"))) == 1
    store.close()
    reopened = TemporalFactStore(path)
    assert len(reopened.as_of(tenant_id="a", known_at=dt("2026-10-26T00:00:00+00:00"))) == 2

def test_valid_time_and_naive_rejection():
    store = TemporalFactStore()
    a = fact().model_copy(update={"valid_from": dt("2026-11-01T00:00:00+00:00"), "valid_until": dt("2026-12-01T00:00:00+00:00")})
    store.append(a)
    assert store.as_of(tenant_id="a", known_at=dt("2026-11-05T00:00:00+00:00"), valid_at=dt("2026-10-31T00:00:00+00:00")) == []
    assert len(store.as_of(tenant_id="a", known_at=dt("2026-11-05T00:00:00+00:00"), valid_at=dt("2026-11-15T00:00:00+00:00"))) == 1
    with pytest.raises(ValueError): store.as_of(tenant_id="a", known_at=datetime(2026, 11, 5))
