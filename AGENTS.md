# Agent notes

- Layout: entry points (`ox_retrieval.py`, `ox_schedule.py`, `state_guard.py`) are in `apps/brainwiki/`; shared modules (`index_health.py`, `runtime_receipt.py`, `macos_guard.py`) are in `packages/retrieval_core/`. Module names stay top-level: root tests and scripts `import runtime_paths` first, and `BASE` is the repository root (`APP_DIR` is the script folder).
- Checks: `python -m unittest discover` (CI also runs `runtime_acceptance.py` and `schedule_acceptance.py`; the latter registers real OS jobs). Enable the pre-commit hook once per clone: `git config core.hooksPath .githooks`.
