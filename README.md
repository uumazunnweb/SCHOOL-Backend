# Umazun School System - Backend
> **DARUSSAHABA:** single school (see README_HA.md, REMOVED.md).
Django 5 + DRF + PostgreSQL modular monolith, 42 module apps, multi-tenant (school_id + RLS), Bearer-token auth.

- `docs/` API_CONTRACT, DATA_MODEL, PERMISSIONS_MATRIX, WORKFLOWS, EVENTS, DECISIONS, DEPLOY_RENDER, MODULE_COVERAGE (read the honesty notes), FRONTEND_NOTES
- `tools/spec_data.py` + `tools/gen_modules.py` generate the table-driven modules; `tools/gen_docs.py` regenerates docs
- `m19_results/engine.py`, `understanding.py` - result calculation and Hausa/English score understanding (pure Python)
- `m36_ai/` - AI assistant (provider interface, permission-filtered tools, confirm-before-write)
- `tests/` - `python -m unittest tests.test_results_engine` runs without Django; the pytest-django suite needs `pip install -r requirements-dev.txt`

Start: see `docs/DEPLOY_RENDER.md` (step 0 = generate and commit migrations, run the tests).
