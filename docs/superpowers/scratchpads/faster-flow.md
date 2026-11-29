# Scratchpad: Faster flow, same checks

## Card
user: "add 1, 2, 3 and 5 as a card on top" / "at 6 also" (asked 2026-11-29). The numbers refer to the lead's six speed suggestions, given in chat right after the report "Why the board got slower" (docs/superpowers/cards/slowdown-report.md). Size: ?. Spec: none yet. Plan: none yet.

## Prompt
In the openKanban plugin, make the flow faster without weakening any check. Five changes:
1. Run the final review and the tests in parallel. Both are read-only on the branch.
2. Run the tests once after the rebase and the fix wave. Rebase before the fix wave. The step log still requires a green run on the exact shipped sha.
3. Remove the fixed selftest sleeps: 5 s (notify), 6 s (hook) and 30 s (child process). Use polling with a short deadline and keep the same coverage. Target: 71 s down to about 30-40 s.
5. Cut bookkeeping commits. Commit the card and scratchpad only at checkpoints (build done, review done, ship), and keep crash resume working.
6. On project cards, review small related plan tasks in batches of 2-3. Keep the review gate and the final whole-branch review.

Not in scope: 4 (a smaller review model on small cards).

Keep as is:
- only the tests role runs tests
- the step log
- the final review on every card
- one fix wave
- verification on the shipped commit

Acceptance:
- selftest wall time measured before and after
- step order and enforcement still pass
- one small card through the new flow logs a single post-fix test run on the shipped sha

## Steps
none

## Branch
none

## Worktree
none

## Head
none

## Step
3 Size

## Done
none

## In flight
research (sonnet): sizing + where each change lands (SKILL.md, flows, board.py step enforcement, selftest sleeps)

## Next action
On the research report: size and drift check.

## Decisions
none

## Open findings
none

## Tests
none

## External state
none

## Notes
- Baseline from the report: selftest 71 s at v0.26.0 (53 s at v0.22.0); small card ~11 backlog.md commits; tests run twice per card.

## Release
none

## Ledger
none
