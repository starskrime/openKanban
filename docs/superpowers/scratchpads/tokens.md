# Scratchpad: Fix board.py tokens

## Card
user: "lets impl 1,3,5 and i am till not thinking this only issues on slownes of development" (item 5: fix board.py tokens so you can see per-model cost per card). Asked 2026-11-29. Size: small. Kind: bug.

## Branch
fix/tokens

## Worktree
.claude/worktrees/tokens

## Head
none

## Step
6 Build

## Steps
none

## Done
- [ ] tokens finds /kanban:kanban sessions; per-card cost (--card)
- [ ] One review (review role)
- [ ] Lead runs the tests, ship

## In flight
implementer (sonnet)

## Next action
On the implementer's report: one review, then the lead runs the tests.

## Decisions
- Root cause (verified): last_kanban_session (board.py:4486-4503) looks for the literal `<command-name>/kanban</command-name>`; the plugin command is recorded as `/kanban:kanban`, so no session matches.
- my call: per card = each subagent attributed to a card by its dispatch description (`Card <slug>: …`, `card:<slug>:`) from the subagent's meta file, falling back to the brief's card line; unattributed agents listed as "other".
- my call: no prompt optimizer for this card — the item text is already a precise prompt; saves an agent (the user's token concern).

## Open findings
none

## Tests
none

## External state
none

## Notes
- Research: docs/research/2026-11-29-slowness-root-causes.md (scripts in docs/ideas/*.py measure the same data).

## Release
none

## Ledger
none
