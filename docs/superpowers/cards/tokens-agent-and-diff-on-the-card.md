# Scratchpad: Tokens, agent and diff on the card

## Card line

- **Tokens, agent and diff on the card** (asked 2026-12-22) — user: "Okay, so create a ticket for each of them and start to work on it one by one, but make sure you're always thinking quality, you're always thinking customer, and you're always thinking delivery. So go ahead.". Size: small. Phase: qa. Scratchpad: `docs/superpowers/scratchpads/tokens-agent-and-diff-on-the-card.md`. Branch: `feat/tokens-agent-and-diff-on-the-card`.
  Prompt: Show on a web board card the tokens used so far, the current agent and phase, and a way to see the branch diff; related to the held idea about a token budget.
  Accept: a card being worked shows its agent and the tokens used so far; its window shows the branch diff, kept up to date

## Card

user: "Okay, so create a ticket for each of them and start to work on it one by one, but make sure you're always thinking quality, you're always thinking customer, and you're always thinking delivery. So go ahead." Asked 2026-12-22. Size: small. Spec and plan: none.

## Prompt

Show on a web board card the tokens used so far, the current agent and phase, and a way to see the branch diff; related to the held idea about a token budget.

## Steps

none

## Done

- [x] size
- [x] build — 3dc126e
- [x] review
- [x] tests
- [ ] ship

## Decisions

- my call: tokens count cached reads too, like `board.py tokens`
- my call: the token budget idea on HOLD stays there

## Open findings

Five findings from the separate review, all fixed.

## Tests

python3 skills/kanban/board.py selftest web -> board.py: selftest passed (web)

## External state

none

## Notes



## Evidence

- Tests: `python3 skills/kanban/board.py selftest web` -> board.py: selftest passed (web) (on 39a02b6)
- Diff: 7 files changed, 133 insertions(+), 10 deletions(-)
- Commits: 39a02b6 feat: tokens, agent and diff on the card
- Open findings: Five findings from the separate review, all fixed.
- Note: branch not rebased on main
- [x] a card being worked shows its agent and the tokens used so far — opened a card in Doing: it showed its agent and 1.2M tokens so far, the number in its agent's transcript
- [x] its window shows the branch diff, kept up to date — opened the Diff tab, then changed one file and added another in the card's worktree: both appeared at the next refresh

## Retro

- Slowed us: none slowed it
- Fix waves: 0
- Open findings at ship: Five findings from the separate review, all fixed.

## Release

A card being worked shows which agent has it, the tokens used so far and when it was last active. Its window has a Diff tab with everything changed so far, files not yet in git included.
