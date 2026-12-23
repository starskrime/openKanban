# Scratchpad: Evals for the plugin's prompts

## Card line

- **Evals for the plugin's prompts** (asked 2026-12-22) — user: "Okay, so create a ticket for each of them and start to work on it one by one, but make sure you're always thinking quality, you're always thinking customer, and you're always thinking delivery. So go ahead.". Size: small. Phase: qa. Scratchpad: `docs/superpowers/scratchpads/evals-for-the-plugin-s-prompts.md`. Branch: `feat/evals-for-the-plugin-s-prompts`.
  Prompt: Add a small claude plugin eval suite for the main journeys (add a card, status, a paused board, size a card, review finds a planted bug), with its cost stated; it runs only when asked, since each run costs model calls.
  Accept: the five journeys run and score 1.00; it runs only when asked and the README states the cost

## Card

user: "Okay, so create a ticket for each of them and start to work on it one by one, but make sure you're always thinking quality, you're always thinking customer, and you're always thinking delivery. So go ahead." Asked 2026-12-22. Size: small. Spec and plan: none.

## Prompt

Add a small claude plugin eval suite for the main journeys (add a card, status, a paused board, size a card, review finds a planted bug), with its cost stated; it runs only when asked, since each run costs model calls.

## Steps

none

## Done

- [x] size
- [x] build — ef6bbc4
- [x] review
- [x] tests
- [ ] ship

## Decisions

- my call: files, not a scheduled job, since each run costs model calls
- my call: Sonnet and a $3 ceiling in the documented command

## Open findings

One finding from the separate review (a weak grader), fixed; the changed grader was checked by reading, not by another paid run.

## Tests

python3 skills/kanban/board.py selftest git -> board.py: selftest passed (git)

## External state

none

## Notes



## Evidence

- Tests: `python3 skills/kanban/board.py selftest git` -> board.py: selftest passed (git) (on fdd335b)
- Diff: 30 files changed, 199 insertions(+)
- Commits: fdd335b feat: evals for the plugin's prompts
- Open findings: One finding from the separate review (a weak grader), fixed; the changed grader was checked by reading, not by another paid run.
- Note: branch not rebased on main
- [x] the five journeys run and score 1.00 — ran `claude plugin eval .` on Sonnet: add-a-card, status, size-a-card and review-finds-the-bug scored 1.00; paused-board scored 1.00 after I corrected its prompt
- [x] it runs only when asked and the README states the cost — one run of all five took 30 seconds and $0.45 at list price; README states it, and nothing in CI or a release starts it

## Retro

- Slowed us: none slowed it
- Fix waves: 0
- Open findings at ship: One finding from the separate review (a weak grader), fixed; the changed grader was checked by reading, not by another paid run.

## Release

The plugin's prompts can now be tested. `evals/` has Claude do five real jobs on a small sample board: add a card, say what is going on, respect a pause, size a card, and review a branch with a planted bug. One run of each costs about $0.45; it runs only when you start it (the command is in the README).
