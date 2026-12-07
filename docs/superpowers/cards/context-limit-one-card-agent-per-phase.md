# Scratchpad: Context limit: one card agent per phase

## Card line

- **Context limit: one card agent per phase** (asked 2026-12-06) — user: "i did face with an issue. i did give a card which context did increase the limit of single agent. what can we do ? what options we have ? / agree with your recomendation". Size: small. Phase: intake. Scratchpad: `docs/superpowers/scratchpads/context-limit-one-card-agent-per-phase.md`. Branch: `feat/context-limit-one-card-agent-per-phase`.
  Prompt: Let a card agent stop at each phase boundary (size, build, review, QA, ship) after writing the scratchpad, and have the Lead dispatch a fresh openkanban:card agent from the scratchpad for the next phase, so each phase starts with empty context; done when a card ships across phase-by-phase agents with the scratchpad as the only handoff.
  Accept: `board.py brief` tells the card agent to work one phase from the scratchpad's Step and stop at its boundary after writing Step, Done and Next action; the card-lead skill, agents/card.md, Lead rule 2 and ref § Card lead say a phase-done report gets a fresh card agent from the scratchpad until ship, Blocked or pause; the brief selftest asserts the phase-boundary stop

## Card

user: "i did face with an issue. i did give a card which context did increase the limit of single agent. what can we do ? what options we have ? / agree with your recomendation" Asked 2026-12-05. Size: small. Spec and plan: none (small).

## Prompt

Let a card agent stop at each phase boundary (size, build, review, QA, ship) after writing the scratchpad, and have the Lead dispatch a fresh openkanban:card agent from the scratchpad for the next phase, so each phase starts with empty context; done when a card ships across phase-by-phase agents with the scratchpad as the only handoff.

## Steps

none

## Done

- [x] size
- [x] build
- [x] review
- [ ] tests
- [ ] ship

## Decisions

- my call: small, no spec — why: wording in 5 files plus one test assert (researcher).
- my call: edit existing rules, add none — why: card-lead has 19 rules, siblings may add; limit 20.
- my call: phases = size, build, review (review+final review), QA, ship(+retro) — why: the Prompt's list.

## Open findings

ship: rebase conflict with v0.56/v0.57 (card-lead rules renumbered, reference.md § Card lead, brief test) resolved on 83d6afa: this card's rule is now 20. Otherwise none (review and final review passed). Note: a real multi-agent run proving phase-by-phase shipping is only possible after release.

## Tests

selftest archive: passed; selftest git: passed (after rebase onto v0.57.0, 83d6afa).

## External state

none

## Notes

Parallel with 3 sibling context-limit cards; they touch hooks.py, the Lead SKILL.md and card-lead SKILL.md, so rebase before ship. The thrash that motivated this: one oversized read made autocompact thrash 3 times.

## Retro

- Slowed us: A SKILL.md intro edit needs the roles-as-skills spec synced (git selftest checks it verbatim), and main moved twice in QA so rebase right before evidence.
- Fix waves: 0
- Open findings at ship: none (review and final review passed). Note: a real multi-agent run proving phase-by-phase shipping is only possible after release.

## Evidence

- Tests: `board.py selftest archive; board.py selftest git` -> selftest passed (archive, git) (on 83d6afa)
- Diff: 7 files changed, 13 insertions(+), 11 deletions(-)
- Commits: 83d6afa Card agent works one phase per dispatch
- Open findings: ship: rebase conflict with v0.56/v0.57 (card-lead rules renumbered, reference.md § Card lead, brief test) resolved on 83d6afa: this card's rule is now 20. Otherwise none (review and final review passed). Note: a real multi-agent run proving phase-by-phase shipping is only possible after release.
- Note: branch not rebased on main
- [x] brief works one phase and stops at its boundary after Step, Done, Next action — skills/kanban/kanban/flow.py card_brief 'for one phase' and 'Phase done: <next phase>'
- [x] card-lead, agents/card.md, Lead rule 2, ref § Card lead say phase-done gets a fresh card agent — skills/card-lead/SKILL.md intro and rule 20, agents/card.md, skills/kanban/SKILL.md rule 2, skills/kanban/reference.md § Card lead
- [x] brief selftest asserts the phase-boundary stop — skills/kanban/tests/test_archive_steps.py asserts 'one phase' and 'Phase done:'

## Release

Changed: the card agent now works one phase per dispatch, and the Lead dispatches a fresh card agent from the scratchpad for the next phase.
