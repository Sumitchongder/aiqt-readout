# Contributing

* Every change to a method comes with a test that checks it against an independent calculation (see `tests/`).
* Do not tune anything on the `test` or `test_extrap` splits. Hyper-parameters are chosen on `val` only (`benchmark.py`).
* Record decisions that affect results in `docs/research_plan.md` (decision log) with the date.
* Run `ruff check src tests` and `pytest -q` before pushing; CI runs both plus the smoke pipeline.
* Never commit IBM Quantum tokens or notebook outputs (`pre-commit install` enables `nbstripout`).
