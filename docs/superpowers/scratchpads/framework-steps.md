# Scratchpad: i see the bug. project configured to use

## Card
user: "i see the bug. project configured to use superpowers as spec driven developement framwrok but process does not use att all. we need to ake sure selected each framework will be used accordingly best practice of sdlc" (asked 2026-11-28, added on the web board, moved to the top). Size: project (SKILL.md, four flows, board.py step log + gate/ship checks, web modal). Kind: bug → branch fix/framework-steps.

## Prompt
The framework a project selects is really used on every card. For superpowers, the lead invokes the named skills at their steps (brainstorming with the builder check, writing-plans, using-git-worktrees, subagent-driven-development, test-driven-development, requesting-code-review, receiving-code-review, verification-before-completion, finishing-a-development-branch, systematic-debugging) and names the skill in every subagent brief; speckit and bmad do the same with their own commands. SKILL.md and the flows make each step's skill or command explicit and mandatory, with a brief template that names it; the lead runs tests only through the tests role. board.py records the steps that ran (board.py step <slug> <name>), and gate and ship refuse when a step the framework requires is missing; the card details modal lists the steps done. Autonomous rules still beat a skill that asks the user; small and project paths stay; existing cards and stories keep working; a step is logged only when it ran. Done when a new card on this project shows each Superpowers step done in order, ship refuses when one is missing, and the same holds for a speckit and a bmad fixture.

## Branch
fix/framework-steps

## Worktree
.claude/worktrees/framework-steps

## Head
none yet

## Step
6 Build, task 2 of 5 review (superpowers:subagent-driven-development)

## Done
- task 1 — e558b88 — why: STEPS table + board.py step (TDD); review approve + 3 fixes.
- task 1 fixes — ad90540; task 2 enforcement — a7ae0d2 — why: plan; review running.
- plan — docs/superpowers/plans/2026-11-28-framework-steps.md — why: superpowers:writing-plans; 5 tasks.
- spec — docs/superpowers/specs/2026-11-28-framework-steps-design.md — why: superpowers:brainstorming (questions opted out) + builder check (8 questions settled as calls in §12b).

## In flight
none

## Next action
Implementer task 1 (STEPS table + board.py step) with superpowers:test-driven-development; then task review.

## Decisions
- my call: this card is run strictly by flows/superpowers.md: every brief names the Superpowers skill to invoke; only the tests role runs tests; lead invokes receiving-code-review, verification-before-completion, finishing-a-development-branch itself — why: the user's bug is exactly that the process was not used.
- my call: size project, Kind bug (fix/ branch).
- my call: the plan's version bump stays out of the tasks: scripts/release.sh bumps plugin.json at ship.

## Open findings
none

## Tests
baseline on 3fd7a52 (tests role): selftest passed; plugin test 22/0.

## External state
v0.22.0 released.

## Notes
- Root cause found (lead's own conduct, 2026-11-28): briefs did not name Superpowers skills; lead ran test commands; nothing in board.py records or checks framework steps. Flow text: skills/kanban/flows/superpowers.md (46 lines).
- Subagent rules: NEVER pkill/killall; never board.py serve/serve stop from the worktree or main checkout; browser checks only on a throwaway copy with its own git init, killed by pid. No `timeout` binary.
- Lesson candidate from start-button: test the real starting state (files left by earlier cards), not only a clean fixture. Story-slug clash: archive fails when docs/superpowers/cards/<slug>.md exists — pick unique slugs (check first).

## Release
none yet

## Ledger
none
