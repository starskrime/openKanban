# Scratchpad: One review instead of two

## Card

user: "Okay, so create a ticket for each of them and start to work on it one by one, but make sure you're always thinking quality, you're always thinking customer, and you're always thinking delivery. So go ahead." Asked 2026-12-22. Size: small. Spec and plan: none.

## Prompt

Merge the reviewer and final reviewer into one review; a second review only for risky cards, with a short written rule for what is risky.

## Branch

feat/one-review-instead-of-two

## Worktree

.claude/worktrees/one-review-instead-of-two

## Head

9a26b9cc3afd0d789a35eac4790caeebae016cb5

## Step

8 Ship

## Steps

none

## Done

- [x] size
- [x] build — 9a26b9c
- [x] review
- [x] tests
- [ ] ship

## In flight

none

## Next action

board.py ship one-review-instead-of-two

## Decisions

- my call: a risky card gets two reviewers side by side, not a second round after the fixes, so it costs no extra waiting
- my call: risky means it can lose or move user data, touches approvals, secrets or permissions, needs a migration, or changes what a release runs

## Open findings

Reviewed with card 12 by two separate read-only reviewers; their findings on Risk (a line of its own, `none`) are fixed here.

## Tests

python3 skills/kanban/board.py selftest archive & a=$!; python3 skills/kanban/board.py selftest git & b=$!; wait $a && wait $b -> board.py: selftest passed (archive); board.py: selftest passed (git)

## External state

none

## Notes

The README's How it works section was rewritten with this, since it described the old steps.

## Release

One good review instead of two similar ones. The final reviewer repeated most of the reviewer's work, so its extra checks moved into the one review and the role is gone. A risky card (your data, approvals, secrets, a migration, or the release itself) gets two independent reviewers at once.

## Ledger

none
