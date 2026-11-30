# Scratchpad: board.py architectural split

## Card
user: "board.py desinged wrongly. we need to do architectural split" (asked 2026-11-29). Size: project (large but clear: no spec doc, the plan below is the design). Research: docs/research/2026-11-29-slowness-root-causes.md.

## Branch
feat/board-split

## Worktree
.claude/worktrees/board-split

## Head
none

## Step
6 Build

## Steps
none

## Plan
1. Implementer (sonnet, 1 agent for the whole split, one commit per module): create the package `skills/kanban/kanban/` and move code out of board.py by responsibility; board.py becomes a thin entry that re-exports the public names (so `import board` in tests and tools keeps working). Why one agent: the moves depend on each other; one context avoids a cold start per module.
2. Implementer moves the selftest (board.py:4537-9440) into `skills/kanban/tests/` modules matching the code modules; `board.py selftest` runs them all. No pruning here (next card).
3. Checks per commit (targeted): python3 -m py_compile on every module; `board.py status`, `config`, `gate`, `tokens` on the real repo; one import-cycle check. No full suite (the user's rule).
4. Final review (opus, final_review role): risk trigger — the change touches every path.
5. Full suite once, in scripts/release.sh. A red release = fix forward.

## Done
- [ ] Package skeleton + board model, locks and parsing
- [ ] Scratchpad, commands, framework steps
- [ ] Metrics, tokens, web server, CLI entry
- [ ] Selftest into tests/ modules
- [ ] Final review (opus)
- [ ] Targeted checks in QA; full suite at release; ship

## In flight
implementer (sonnet)

## Next action
On the implementer's report: final review.

## Decisions
- my call: board.py stays at skills/kanban/board.py as the only entry point (hooks.json, SKILL.md, release.sh, register.tsx and the cached plugin path all call it); it re-exports names so existing imports keep working.
- my call: modules by responsibility (target names, the implementer may adjust): model (Board, Card, parse/save, locks), scratchpad, commands (pick, gate, move, archive, evidence, ship, pause/resume/verify), steps, metrics, tokens, web (server, routes), config (DEFAULTS, setup, check_setup), cli (main dispatch). No module over about 1,500 lines; no import cycles (shared helpers go to a low-level module).
- my call: stdlib only; no behaviour change, no renamed CLI commands, no output change.
- my call: tests are moved, not pruned (Prune the selftest is the next card).

## Open findings
none

## Tests
none

## External state
none

## Notes
- board.py today: 9,440 lines; MARK sections scratchpad :654, commands :733, framework steps :1955, metrics :3267, web :3514, tokens :4441, selftest :4537-9440; 202 top-level defs/classes.
- hooks/hooks.json calls `board.py hook`, `board.py title`, `board.py update-check`.

## Release
none

## Ledger
none
