# Plan: Detect stuck card agents

Spec: `docs/superpowers/specs/2026-12-05-detect-stuck-card-agents-design.md`.

1. Tests first: `skills/kanban/tests/test_watch.py` with `selftest_watch`; register group `watch` in `tests/__init__.py`. Red.
2. `skills/kanban/kanban/watch.py`: `heartbeat(root, call)` (never raises), `watch_rows(root)` (verdicts), `watch_text(rows)`.
3. `hooks.py`: call `heartbeat` first in `hook()` inside try/except.
4. `config.py`: DEFAULTS `watch` and check_setup validation.
5. `cli.py` dispatch `watch [--json]`; `base.py` usage line.
6. `flow.py` pane_data: `last_activity`, `stuck`; `web/board.js` renderInflight line and badge; the change signature includes them.
7. SKILL.md Lead rule 12; reference.md § Card lead line.
8. Green: `python3 skills/kanban/board.py selftest watch`, plus `web` and `hooks` groups if they exist.
