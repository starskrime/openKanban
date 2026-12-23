# Scratchpad: One review instead of two

## Card line

- **One review instead of two** (asked 2026-12-22) — user: "Okay, so create a ticket for each of them and start to work on it one by one, but make sure you're always thinking quality, you're always thinking customer, and you're always thinking delivery. So go ahead.". Size: small. Phase: qa. Scratchpad: `docs/superpowers/scratchpads/one-review-instead-of-two.md`. Branch: `feat/one-review-instead-of-two`. After: `Read-only reviewer agent`.
  Prompt: Merge the reviewer and final reviewer into one review; a second review only for risky cards, with a short written rule for what is risky.
  Accept: the final reviewer role is gone and no instruction names it; the reviewer holds its rules; a card with a Risk field gets two reviewers

## Card

user: "Okay, so create a ticket for each of them and start to work on it one by one, but make sure you're always thinking quality, you're always thinking customer, and you're always thinking delivery. So go ahead." Asked 2026-12-22. Size: small. Spec and plan: none.

## Prompt

Merge the reviewer and final reviewer into one review; a second review only for risky cards, with a short written rule for what is risky.

## Steps

none

## Done

- [x] size
- [x] build — 9a26b9c
- [x] review
- [x] tests
- [ ] ship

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

## Evidence

- Tests: `python3 skills/kanban/board.py selftest archive & a=$!; python3 skills/kanban/board.py selftest git & b=$!; wait $a && wait $b` -> board.py: selftest passed (archive); board.py: selftest passed (git) (on f794dbe)
- Diff: 14 files changed, 62 insertions(+), 55 deletions(-)
- Commits: f794dbe feat: one review per card, two for a risky one
- Open findings: Reviewed with card 12 by two separate read-only reviewers; their findings on Risk (a line of its own, `none`) are fixed here.
- Note: branch not rebased on main
- [x] the final reviewer role is gone and no instruction names it — the final-reviewer skill is gone and selftest git fails if any instruction still names it
- [x] the reviewer holds its rules — the reviewer's rules now hold the final reviewer's own ones: nothing added or dropped, no guard or test removed, nothing irreversible slipped in
- [x] a card with a Risk field gets two reviewers — selftest archive: a card with Risk: asks for two reviewers in the brief's first line, a card without it for one

## Retro

- Slowed us: none slowed it
- Fix waves: 0
- Open findings at ship: Reviewed with card 12 by two separate read-only reviewers; their findings on Risk (a line of its own, `none`) are fixed here.

## Release

One good review instead of two similar ones. The final reviewer repeated most of the reviewer's work, so its extra checks moved into the one review and the role is gone. A risky card (your data, approvals, secrets, a migration, or the release itself) gets two independent reviewers at once.
