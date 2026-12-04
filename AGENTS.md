# JANUS contributor guide

JANUS is a local Python toolkit for temporal facts, relationships and evidence-backed hypotheses. It is a library, not a hosted service. Start with [README.md](README.md) and [tests/test_store.py](tests/test_store.py).

## Start here

- [contracts.py](valo_janus/contracts.py) defines `WorldFact` and evidence standing; [store.py](valo_janus/store.py) implements the SQLite `TemporalFactStore`.
- [graph.py](valo_janus/graph.py) handles temporal relationships; [hypotheses.py](valo_janus/hypotheses.py) defines hypothesis types.
- [evidence.py](valo_janus/evidence.py) assesses evidence, [outcomes.py](valo_janus/outcomes.py) evaluates recorded outcomes, and [bridges.py](valo_janus/bridges.py) maps external records into facts.

Run from the repository root in a Python 3.11+ virtual environment:

```sh
python -m pip install -e '.[test]'
python -m pytest -q
```

## Boundaries

Use synthetic facts, relationships and temporary databases. Preserve the distinction between validity time and when the fact became known. Tenant scoping is not a production authorization boundary. Evidence standing, a hypothesis and a recorded outcome are not interchangeable; an outcome assessment does not establish causation. Do not commit live feeds, credentials, private integration contracts or local database files.
