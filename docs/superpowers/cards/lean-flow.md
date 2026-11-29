# Scratchpad: Follow-up: we need to make sure if user select

## Card line

- **Follow-up: we need to make sure if user select** (asked 2026-11-29) — user: "something wrong after this implies. simple task takes hours to complete. do research and revert that back". Size: small. Phase: build. Branch: `fix/lean-flow`. Scratchpad: `docs/superpowers/scratchpads/lean-flow.md`. Follow-up of: `docs/superpowers/cards/framework-adopt-defaults.md` (v0.25.0). Kind: bug.
  Prompt: so many agents creates and process i svery slow simple task takes hours to complete and everthing started after this shipped. eats so many toklen and very slow also does not folow the agent-model configurations. something is wrong and bad.

## Card

user: "something wrong after this implies. simple task takes hours to complete. do research and revert that back" + their prompt: "so many agents creates and process i svery slow simple task takes hours to complete and everthing started after this shipped. eats so many toklen and very slow also does not folow the agent-model configurations. something is wrong and bad." (asked 2026-11-29). Follow-up of docs/superpowers/cards/framework-adopt-defaults.md (v0.25.0). Kind: bug. Size: small.

## Done

- [x] Docs: SKILL.md + 4 flows back to the v0.22.0 flow, 2-3 agents per small card — 8e085c1 + 9a1f7cf
- [x] Code: DEFAULTS steps False; steps opt-in; tests role marked unused — 8e085c1 + 9a1f7cf
- [x] One review (sonnet): 1 Must (still up to 5 agents) + 2 Should, fixed in 9a1f7cf
- [x] Lead ran the tests (selftest, node --check, validate, 23/23) on 9a1f7cf; shipped v0.28.1

## Decisions

- user's answer (2026-11-29): "Revert v0.23.0" (of: lean flow / revert v0.23.0 / only steps off).
- my call: revert the behaviour, not the git history: a git revert of v0.23.0 conflicts with v0.24-v0.28 built on it. Flow back to v0.22.0 (one implementer + one reviewer, lead runs tests, no step log, no required brief header, no separate tests role); step code kept dormant behind `steps: true` (opt-in), default false. Later features (Ready for review/QA columns, move, Configuration page, faster flow pairs) stay.
- my call: this project's .claude/kanban.json set to steps: false now (the user's decision), so this card runs lean.
- admitted: task 7 review of parallel-cards ran on opus though config says review = sonnet; agent models strictly from config from now on.
- research: report "Why the board got slower" (docs/superpowers/cards/slowdown-report.md): v0.23.0 caused the slowdown; v0.25.0 added no agents.

## Open findings

none

## Tests

selftest passed; node --check clean; validation passed; plugin test 23/0 — on 9a1f7cf (lead)

## External state

none

## Notes

- v0.22.0 flow text: git show v0.22.0:skills/kanban/SKILL.md and git show v0.22.0:skills/kanban/flows/superpowers.md (and plain/speckit/bmad).

## Evidence

- Tests: `selftest; node --check; plugin validate; plugin test` -> selftest passed; node --check clean; validation passed; 23 tests 0 fail on 9a1f7cf (code identical on e0580e3) (on e0580e3)
- Diff: 7 files changed, 73 insertions(+), 103 deletions(-)
- Commits: e0580e3 fix: 2-3 agents per small card; tests role marked unused; d8c17ec fix: back to the lean v0.22 flow; steps opt-in
- Open findings: none
- [x] agents per small card back to 2-3 — SKILL.md:121 + 4 flows: 1 implementer + 1 review + fix only if needed
- [x] v0.23.0 heavy flow no longer required — no step log/tests-role-only/brief header/parallel/batch rules; steps default false (DEFAULTS), opt-in steps:true
- [x] agent models from config — SKILL.md Roles: models strictly from board.py config

## Retro

- Slowed us: The card itself used 3 agents (implementer, review, one fix round); the v0.22 text restored still allowed 5 agents until the review caught it.
- Fix waves: 0
- Open findings at ship: none

## Release

v0.28.1, 2026-11-29, commits 8e085c1..e0580e3
