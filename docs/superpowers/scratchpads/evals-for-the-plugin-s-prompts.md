# Scratchpad: Evals for the plugin's prompts

## Card

user: "Okay, so create a ticket for each of them and start to work on it one by one, but make sure you're always thinking quality, you're always thinking customer, and you're always thinking delivery. So go ahead." Asked 2026-12-22. Size: small. Spec and plan: none.

## Prompt

Add a small claude plugin eval suite for the main journeys (add a card, status, a paused board, size a card, review finds a planted bug), with its cost stated; it runs only when asked, since each run costs model calls.

## Branch

feat/evals-for-the-plugin-s-prompts

## Worktree

.claude/worktrees/evals-for-the-plugin-s-prompts

## Head

ef6bbc4bbbdf9910e7415651fe2e60cb8f7bc8d9

## Step

8 Ship

## Steps

none

## Done

- [x] size
- [x] build — ef6bbc4
- [x] review
- [x] tests
- [ ] ship

## In flight

none

## Next action

board.py ship evals-for-the-plugin-s-prompts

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



## Release

The plugin's prompts can now be tested. `evals/` has Claude do five real jobs on a small sample board: add a card, say what is going on, respect a pause, size a card, and review a branch with a planted bug. One run of each costs about $0.45; it runs only when you start it (the command is in the README).

## Ledger

none
