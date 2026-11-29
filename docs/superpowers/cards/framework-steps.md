# Scratchpad: i see the bug. project configured to use

## Card line

- **i see the bug. project configured to use** (asked 2026-11-28) — user: "i see the bug. project configured to use superpowers as spec driven developement framwrok but process does not use att all. we need to ake sure selected each framework will be used accordingly best practice of sdlc". Size: project. Phase: build. Kind: bug. Spec: `docs/superpowers/specs/2026-11-28-framework-steps-design.md`. Plan: `docs/superpowers/plans/2026-11-28-framework-steps.md`. Branch: fix/framework-steps. Scratchpad: `docs/superpowers/scratchpads/framework-steps.md`.
  Prompt: The framework a project selects is really used on every card. For superpowers, the lead invokes the named skills at their steps (brainstorming with the builder check, writing-plans, using-git-worktrees, subagent-driven-development, test-driven-development, requesting-code-review, receiving-code-review, verification-before-completion, finishing-a-development-branch, systematic-debugging) and names the skill in every subagent brief; speckit and bmad do the same with their own commands. SKILL.md and the flows make each step's skill or command explicit and mandatory, with a brief template that names it; the lead runs tests only through the tests role. board.py records the steps that ran (board.py step <slug> <name>), and gate and ship refuse when a step the framework requires is missing; the card details modal lists the steps done. Autonomous rules still beat a skill that asks the user; small and project paths stay; existing cards and stories keep working; a step is logged only when it ran. Done when a new card on this project shows each Superpowers step done in order, ship refuses when one is missing, and the same holds for a speckit and a bmad fixture.

## Card

user: "i see the bug. project configured to use superpowers as spec driven developement framwrok but process does not use att all. we need to ake sure selected each framework will be used accordingly best practice of sdlc" (asked 2026-11-28, added on the web board, moved to the top). Size: project (SKILL.md, four flows, board.py step log + gate/ship checks, web modal). Kind: bug → branch fix/framework-steps.

## Prompt

The framework a project selects is really used on every card. For superpowers, the lead invokes the named skills at their steps (brainstorming with the builder check, writing-plans, using-git-worktrees, subagent-driven-development, test-driven-development, requesting-code-review, receiving-code-review, verification-before-completion, finishing-a-development-branch, systematic-debugging) and names the skill in every subagent brief; speckit and bmad do the same with their own commands. SKILL.md and the flows make each step's skill or command explicit and mandatory, with a brief template that names it; the lead runs tests only through the tests role. board.py records the steps that ran (board.py step <slug> <name>), and gate and ship refuse when a step the framework requires is missing; the card details modal lists the steps done. Autonomous rules still beat a skill that asks the user; small and project paths stay; existing cards and stories keep working; a step is logged only when it ran. Done when a new card on this project shows each Superpowers step done in order, ship refuses when one is missing, and the same holds for a speckit and a bmad fixture.

## Done

- task 2 fix b2b2636; task 3 8e47f81; task 3 nits 6211330; task 4 7086b75; task 5 b5295df — each reviewed per task (TDD).
- final review (requesting-code-review) Must: --adopt could mark tests/verification done; fixed in bc088c2 (rebased 67e8904) with rebased-sha evidence, card Branch first, enforcement for new cards. Scoped check: all fixed. Tests role on 67e8904: selftest passed, validate passed, 22/0.
- task 1 — e558b88 — why: STEPS table + board.py step (TDD); review approve + 3 fixes.
- task 1 fixes — ad90540; task 2 enforcement — a7ae0d2 — why: plan; review running.
- plan — docs/superpowers/plans/2026-11-28-framework-steps.md — why: superpowers:writing-plans; 5 tasks.
- spec — docs/superpowers/specs/2026-11-28-framework-steps-design.md — why: superpowers:brainstorming (questions opted out) + builder check (8 questions settled as calls in §12b).

## Decisions

- my call: this card is run strictly by flows/superpowers.md: every brief names the Superpowers skill to invoke; only the tests role runs tests; lead invokes receiving-code-review, verification-before-completion, finishing-a-development-branch itself — why: the user's bug is exactly that the process was not used.
- my call: size project, Kind bug (fix/ branch).
- my call: the plan's version bump stays out of the tasks: scripts/release.sh bumps plugin.json at ship.

## Open findings

none

## Tests

Tests passed (tests role): selftest; node --check; plugin validate; plugin test 22/0 on 67e8904 (rebased).

## External state

v0.22.0 released.

## Notes

- Root cause found (lead's own conduct, 2026-11-28): briefs did not name Superpowers skills; lead ran test commands; nothing in board.py records or checks framework steps. Flow text: skills/kanban/flows/superpowers.md (46 lines).
- Subagent rules: NEVER pkill/killall; never board.py serve/serve stop from the worktree or main checkout; browser checks only on a throwaway copy with its own git init, killed by pid. No `timeout` binary.
- Lesson candidate from start-button: test the real starting state (files left by earlier cards), not only a clean fixture. Story-slug clash: archive fails when docs/superpowers/cards/<slug>.md exists — pick unique slugs (check first).

## Evidence

- Tests: `python3 skills/kanban/board.py selftest; node --check board.js; claude plugin validate .; claude plugin test .` -> board.py: selftest passed; Validation passed; 22 tests 0 fail (on 67e8904)
- Diff: 11 files changed, 1162 insertions(+), 22 deletions(-)
- Commits: 67e8904 fix: adopt cannot skip tests, evidence needs the rebased sha, steps enforced on new cards; 201b17e framework steps: SKILL.md, flows, brief template, changelog 0.23.0; 9fe1aac web board: Steps block in the card modal; f9c73db fix: brief pastes accepted lessons, cheaper hook reminders; f75ebfa board.py brief and advisory hook reminders for framework steps; 4ba625d fix: approval ship exits 2 on a missing step; fb280b5 board.py: refuse gate, ship and archive when a framework step is missing; 0e75d50 fix: step slug check, tests slot order, bmad start time; +1 more
- Open findings: none
- [x] the selected framework's process is used on every card — SKILL.md + four flows name each skill/command; board.py brief names it in every subagent brief
- [x] steps are recorded and ship refuses when one is missing — board.py step + gate/evidence/approval ship/archive enforcement, selftest incl. the adopt repro
- [x] same for speckit and bmad — STEPS table + selftest fixtures for all four frameworks

## Retro

- Slowed us: The final review found --adopt could mark tests and verification done on a new card, which would have reopened the very bug the user reported; one fix wave closed it.
- Fix waves: 0
- Open findings at ship: none
Lesson candidate: Name the Superpowers skill to invoke in every subagent brief, and send every test run to the tests role.

## Release

v0.23.0 (2026-11-28): e558b88..67e8904. scripts/release.sh 0.23.0.
