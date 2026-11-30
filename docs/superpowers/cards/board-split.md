# Scratchpad: board.py architectural split

## Card line

- **board.py architectural split** (asked 2026-11-29) — user: "board.py desinged wrongly. we need to do architectural split". Size: project. Phase: build. Branch: `feat/board-split`. Scratchpad: `docs/superpowers/scratchpads/board-split.md`. Research: `docs/research/2026-11-29-slowness-root-causes.md` (board.py is one 9,440-line file; agents made ~2,000 sed/grep calls to navigate it).
  Accept: board.py stays the entry point (hooks, SKILL.md and release.sh call it unchanged) and is a thin wrapper; the code lives in modules by responsibility, none over about 1,500 lines and with no circular imports; the selftest moves into its own test modules with behaviour unchanged (full suite green at release)

## Card

user: "board.py desinged wrongly. we need to do architectural split" (asked 2026-11-29). Size: project (large but clear: no spec doc, the plan below is the design). Research: docs/research/2026-11-29-slowness-root-causes.md.

## Steps

none

## Done

- [x] Package skeleton: base, config, model — 6fb9bb1
- [x] Scratchpad, commands, framework steps — 10fe28d
- [x] Metrics, tokens, web, cards, cli — 9595b2f
- [x] Thin board.py (86 lines) + selftest into 11 tests/ modules — 7dfb430
- [x] Final review (opus) + one fix round — a146d17 (13 lost decorators restored; AST diff vs main: 5 intended changes only)
- [ ] Targeted checks in QA; full suite at release; ship

## Decisions

- my call: board.py stays at skills/kanban/board.py as the only entry point (hooks.json, SKILL.md, release.sh, register.tsx and the cached plugin path all call it); it re-exports names so existing imports keep working.
- my call: modules by responsibility (target names, the implementer may adjust): model (Board, Card, parse/save, locks), scratchpad, commands (pick, gate, move, archive, evidence, ship, pause/resume/verify), steps, metrics, tokens, web (server, routes), config (DEFAULTS, setup, check_setup), cli (main dispatch). No module over about 1,500 lines; no import cycles (shared helpers go to a low-level module).
- my call: stdlib only; no behaviour change, no renamed CLI commands, no output change.
- my call: tests are moved, not pruned (Prune the selftest is the next card).

## Open findings

- The implementer's targeted checks compared read-only commands only; none took a lock, so the lost decorators were invisible. Targeted checks for a refactor must exercise write paths and locks.

## Tests

none

## External state

none

## Notes

- Result: 17 modules in skills/kanban/kanban/ (largest steps 614), 11 test modules (largest test_web_server 1,011); 14 commands + hook byte-identical to main; no cycles; selftest not run (release only).
- board.py today: 9,440 lines; MARK sections scratchpad :654, commands :733, framework steps :1955, metrics :3267, web :3514, tokens :4441, selftest :4537-9440; 202 top-level defs/classes.
- hooks/hooks.json calls `board.py hook`, `board.py title`, `board.py update-check`.

## Evidence

- Tests: `targeted: command output diff vs main (14 commands + hook), AST diff vs main, write path in a temp repo (init/add/pick/move/pause/resume), lock tests one at a time; full suite runs in release.sh` -> outputs identical; AST: 5 intended diffs only; write path exit 0; lock tests passed on a146d17 (on a146d17)
- Diff: 31 files changed, 10101 insertions(+), 9518 deletions(-)
- Commits: a146d17 fix: restore the decorators lost in the split; 7dfb430 refactor: thin board.py entry and the selftest into tests/; 9595b2f refactor: metrics, tokens, web, cards and cli out of board.py; 10fe28d refactor: scratchpad, commands and framework steps out of board.py; 6fb9bb1 refactor: base, config and model out of board.py
- Open findings: - The implementer's targeted checks compared read-only commands only; none took a lock, so the lost decorators were invisible. Targeted checks for a refactor must exercise write paths and locks.
- Note: branch not rebased on main
- [x] board.py stays the entry point and is a thin wrapper — board.py 86 lines; hooks, SKILL.md, release.sh, register.tsx unchanged
- [x] modules by responsibility, none over ~1,500 lines, no cycles — 17 modules, largest 614; import graph has no cycle
- [x] selftest moved with behaviour unchanged — 11 test modules; proven by the full suite in release.sh

## Retro

- Slowed us: The split dropped every top-level decorator, invisible to read-only checks; the opus review caught it by an AST comparison.
- Fix waves: 1
- Open findings at ship: - The implementer's targeted checks compared read-only commands only; none took a lock, so the lost decorators were invisible. Targeted checks for a refactor must exercise write paths and locks.
Lesson candidate: A refactor's targeted checks must exercise the write paths and locks, not only read-only commands.

## Release

v0.35.0, 2026-11-29: board.py split into a package of 17 modules; tests in 11 modules; no behaviour change
