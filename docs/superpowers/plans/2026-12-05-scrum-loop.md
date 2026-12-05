# Plan: Scrum loop

Spec: `docs/superpowers/specs/2026-12-05-scrum-loop-design.md`. Worktree `.claude/worktrees/scrum-loop-product-goal-run-goal-run-review-run-retro`, branch `feat/scrum-loop-product-goal-run-goal-run-review-run-retro`.

### Task 1 Failing tests
- [ ] `skills/kanban/tests/test_scrum.py` with `selftest_scrum`, group `scrum` in `tests/__init__.py`; `board.py selftest scrum` red.

### Task 2 Goal and run goal
- [ ] `Board.goal`, `Board.run_goal` (model.py); `status` prints them; `card_brief` names the Goal; `resume --cards N [--goal T]` writes or clears `Run goal:`.

### Task 3 Metrics SLE and age
- [ ] `flow_metrics` returns `sle`, `age`, `cards`; `metrics_text` prints the SLE line and ages with ALERT.

### Task 4 Run review and run retro
- [ ] `kanban/run.py`: `run_start`, `run_review`, `run_retro`; cli `run-review`, `run-retro`; USAGE lines.

### Task 5 Prose
- [ ] SKILL.md Route row and step 9; reference.md § Intake and § Steps; card-lead rule 6 names the Goal line; CHANGELOG.

Tests: `python3 skills/kanban/board.py selftest scrum gates parallel groups` (targeted); the full suite runs once in release.sh via ship.
