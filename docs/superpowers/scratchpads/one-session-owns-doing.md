# Scratchpad: One session owns the Doing card

## Card
user: "yes, add audit findings as backlog cards" (asked 2026-11-28). Audit: docs/audits/2026-11-28-repo-audit.md, finding 3. Size: small. Spec/plan: none (small).

## Prompt
Give the Doing card one owning session. Case: session A works card X, session B runs /kanban start, pick answers Doing X, and both edit one branch. Fix: in hook(), on a board subagent call, write .claude/kanban-lead (card title and session_id) if missing or naming another card, and deny other session ids while that card is in Doing, keeping the other: way out. Smallest fix, stdlib only, one board.py selftest with two session ids that fails if it breaks.

## Branch
fix/one-session-owns-doing

## Worktree
.claude/worktrees/one-session-owns-doing

## Head
fa9b8fe

## Step
7 Review (task review + final review in parallel)

## Done
- tests + lock fa9b8fe — why: two sessions must not work one card; lead_reason() in hook(), lock .claude/kanban-lead {card, session}, gitignored; tests fixed for message case and the new gitignore line. selftest passed.

## In flight
none

## Next action
In flight: task review + final review (focus: never lock the user out of their own card after crash/clear/new session). Then fixes, validation, ship v0.4.2.

## Decisions
- my call: Size small (hook() + a lead file + selftest).
- my call: release as v0.4.2 (patch).

## Open findings
none

## Tests
command: python3 skills/kanban/board.py selftest

## External state
v0.4.1 released. User's web board server runs from the main checkout's board.py (port 61560).

## Notes
- Subagent rules: NEVER pkill/killall; never board.py serve/serve stop from the worktree or main checkout. No `timeout` binary.
- The audit's fix: in hook(), on a board subagent call, write .claude/kanban-lead (card title + session_id) if missing or naming another card; deny board subagents from any other session_id while that card is in Doing, keeping the `other:` way out.

## Release
none yet

## Ledger
none
