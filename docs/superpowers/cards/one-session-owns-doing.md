# Scratchpad: One session owns the Doing card

## Card line

- ~~**One session owns the Doing card**~~ (asked 2026-11-28) — user: "yes, add audit findings as backlog cards". Size: small. Phase: review. Branch: fix/one-session-owns-doing. Scratchpad: `docs/superpowers/scratchpads/one-session-owns-doing.md`. Audit: `docs/audits/2026-11-28-repo-audit.md`, finding 3.
  Prompt: Give the Doing card one owning session. Case: session A works card X, session B runs /kanban start, pick answers Doing X, and both edit one branch. Fix: in hook(), on a board subagent call, write .claude/kanban-lead (card title and session_id) if missing or naming another card, and deny other session ids while that card is in Doing, keeping the other: way out. Smallest fix, stdlib only, one board.py selftest with two session ids that fails if it breaks.

## Card

user: "yes, add audit findings as backlog cards" (asked 2026-11-28). Audit: docs/audits/2026-11-28-repo-audit.md, finding 3. Size: small. Spec/plan: none (small).

## Prompt

Give the Doing card one owning session. Case: session A works card X, session B runs /kanban start, pick answers Doing X, and both edit one branch. Fix: in hook(), on a board subagent call, write .claude/kanban-lead (card title and session_id) if missing or naming another card, and deny other session ids while that card is in Doing, keeping the other: way out. Smallest fix, stdlib only, one board.py selftest with two session ids that fails if it breaks.

## Done

- review fixes 777dba8 — why: both reviews found a crashed or cleared session locked the user out; takeover by /kanban resume|start|continue prompt, release on resume and pause now, refused calls never claim.
- tests + lock fa9b8fe — why: two sessions must not work one card; lead_reason() in hook(), lock .claude/kanban-lead {card, session}, gitignored; tests fixed for message case and the new gitignore line. selftest passed.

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

v0.4.2 (2026-11-28). Commits fix: one session owns the Doing card + fix: /kanban resume takes over… (rebased from fix/one-session-owns-doing). Released with scripts/release.sh 0.4.2.
