# JANUS

A local temporal fact journal, relationship graph and evidence-backed hypothesis toolkit. Record both when a fact is valid and when it became known. Query historical states and assess hypotheses against recorded evidence.

## Start here

```sh
git clone https://github.com/rrglab/janus.git
cd janus
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -e '.[test]'
python -m pytest -q
```

Python 3.11+. SQLite and Pydantic. Tests demonstrate tenant-scoped temporal queries, evidence checks and outcome assessments using synthetic data. See `tests/test_store.py` for an example. An observation is not necessarily true, a hypothesis is not a prediction, and an outcome assessment does not establish causality. Not a production multi-tenant security boundary.

**AI agent?** Read [AGENTS.md](AGENTS.md). [RSAL 1.0](LICENSE), source-available.

## Licensing (prospective)
[RSAL 1.0](LICENSE): up to two commercial human users free; from the third a commercial license is required. AI agents do not count. Prior MIT grants remain valid. [Paid subscriptions](https://github.com/rrglab/rrglab/blob/main/COMMERCIAL-SUBSCRIPTION-POLICY.txt).
