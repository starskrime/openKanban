# Scratchpad: Scratchpad in and out by hook

## Card

user: "Okay, so create a ticket for each of them and start to work on it one by one, but make sure you're always thinking quality, you're always thinking customer, and you're always thinking delivery. So go ahead." Asked 2026-12-22. Size: small. Spec and plan: none.

## Prompt

A SubagentStart hook puts the card's scratchpad into its card agent, and a SubagentStop hook refuses the finish while Step, Done or Next action is stale, without ever looping forever.

## Branch

feat/scratchpad-in-and-out-by-hook

## Worktree

.claude/worktrees/scratchpad-in-and-out-by-hook

## Head

75578aa5f1668f392201fed27466eb04d51470ad

## Step

8 Ship

## Steps

none

## Done

- [x] size
- [x] build — 75578aa
- [x] review
- [x] tests
- [ ] ship

## In flight

none

## Next action

board.py ship scratchpad-in-and-out-by-hook

## Decisions

- my call: with several agents dispatched at once the hook hands over nothing, because the start event does not say which card it is for
- my call: the check also sits on SubagentHandback, the call that ends an agent's run in auto mode, where a stop hook comes too late

## Open findings

I read the diff myself and tested it live; no separate reviewer. The first live run showed the stop hook alone never refuses in auto mode; fixed.

## Tests

python3 skills/kanban/board.py selftest watch git -> board.py: selftest passed (git watch)

## External state

none

## Notes

A scratchpad over 9,000 characters is not handed over; the agent reads it itself.

## Evidence

- Tests: `python3 skills/kanban/board.py selftest watch git` -> board.py: selftest passed (git watch) (on a709c2e)
- Diff: 6 files changed, 189 insertions(+), 5 deletions(-)
- Commits: a709c2e Scratchpad in and out by hook
- Open findings: I read the diff myself and tested it live; no separate reviewer. The first live run showed the stop hook alone never refuses in auto mode; fixed.
- Note: branch not rebased on main
- [x] a card agent starts with its card's scratchpad in its context — live run on a demo board: the card agent quoted its Next action without one tool call
- [x] its report is sent back while Step, Done or Next action is empty, untouched or uncommitted — live run: the agent's report was refused with the reason (not updated since you began) and the file named; selftest watch covers empty, uncommitted and old scratchpads
- [x] an agent is sent back at most once — live run: the second report went through; selftest watch: one refusal per agent, and none for a shipped or unknown card

## Retro

- Slowed us: The unit tests were green while the stop check did nothing in a real session; only the live run showed it.
- Fix waves: 0
- Open findings at ship: I read the diff myself and tested it live; no separate reviewer. The first live run showed the stop hook alone never refuses in auto mode; fixed.
Lesson candidate: A hook is done when a live session shows it firing, not when its unit test is green.

## Release

A card agent now starts with its scratchpad already in front of it, and it cannot hand over a stale one. If Step, Done or Next action is empty, the file was not touched, or it is not committed, its report is sent back once with what is missing. The second try always goes through, so an agent is never held in a loop.

## Ledger

none
