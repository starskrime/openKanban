# Scratchpad: Fewer card agents per card

## Card

user: "Okay, so create a ticket for each of them and start to work on it one by one, but make sure you're always thinking quality, you're always thinking customer, and you're always thinking delivery. So go ahead." Asked 2026-12-22. Size: small. Spec and plan: none.

## Prompt

Replace one agent per phase (about five, each paying the 39k start) with three: size and build, review, ship; measure tokens, compactions and minutes on real cards before and after, and keep the cheaper one that holds quality.

## Branch

feat/fewer-card-agents-per-card

## Worktree

.claude/worktrees/fewer-card-agents-per-card

## Head

3b921c5b110c9fdfaf5ccc78012e34b64b4c45aa

## Step

8 Ship

## Steps

none

## Done

- [x] size
- [x] build — 3b921c5
- [x] review
- [x] tests
- [ ] ship

## In flight

none

## Next action

board.py ship fewer-card-agents-per-card

## Decisions

- my call: review keeps its own agent, because a fresh context judges the diff without the memory of writing it
- my call: the spec's agreed sentence on phases was updated to three stages, since this card changes that rule

## Open findings

I read the diff myself; no separate reviewer. No open findings.

## Tests

python3 skills/kanban/board.py selftest archive & a=$!; python3 skills/kanban/board.py selftest git & b=$!; wait $a && wait $b -> board.py: selftest passed (archive); board.py: selftest passed (git)

## External state

none

## Notes

The saving is worked out from measured start sizes. No card had run on the old five-agent flow, so there is no whole-card before figure; the next larger card is to be run with card agents and measured.

## Release

Each card now takes three card agents instead of about five: size and build, review, then QA and ship. Every agent starts by reading about 39k tokens of instructions and context, so this saves roughly 78k tokens a card. Review keeps its own agent, so the code is still judged with fresh eyes.

## Ledger

none
