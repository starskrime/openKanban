# Scratchpad: Faster board.py tokens and dead code

## Card line

- **Faster board.py tokens and dead code** (asked 2026-11-28) — user: "yes, add audit findings as backlog cards". Size: small. Phase: build. Branch: fix/tokens-dead-code. Scratchpad: `docs/superpowers/scratchpads/tokens-dead-code.md`. Audit: `docs/audits/2026-11-28-repo-audit.md`, findings 13 and 14.
  Prompt: Speed up tokens and remove dead code. Case: last_kanban_session reads every transcript jsonl before picking the newest, which takes minutes with many large sessions; fix by sorting files by modification time, newest first, and returning the first one containing the marker. Also delete the dead version branch and the version entry in the no-board-needed tuple in run(), and the duplicate contextlib and io imports in selftest(). Smallest fix, stdlib only, a board.py selftest for the tokens ordering, and selftest must still pass.

## Card

user: "yes, add audit findings as backlog cards" (asked 2026-11-28). Audit: docs/audits/2026-11-28-repo-audit.md, findings 13 and 14. Size: small. Spec/plan: none (small).

## Prompt

Speed up tokens and remove dead code. Case: last_kanban_session reads every transcript jsonl before picking the newest, which takes minutes with many large sessions; fix by sorting files by modification time, newest first, and returning the first one containing the marker. Also delete the dead version branch and the version entry in the no-board-needed tuple in run(), and the duplicate contextlib and io imports in selftest(). Smallest fix, stdlib only, a board.py selftest for the tokens ordering, and selftest must still pass.

## Done

- test + fix f855c59 — why: tokens read every transcript before picking the newest (80 s -> 34 s on a 23 GB test folder, same output); dead version branch and duplicate imports removed.

## Decisions

- my call: Size small. Release v0.4.6.
- my call: finding 14's dead code: re-verify each line is still dead after v0.4.x changes (the `recall` branch in run() is NOT dead: selftest calls run() directly — keep it).

## Open findings

none

## Tests

command: python3 skills/kanban/board.py selftest

## External state

v0.4.5 released.

## Notes

- Subagent rules: NEVER pkill/killall; never board.py serve/serve stop from the worktree or main checkout. No `timeout` binary.

## Release

v0.4.6 (2026-11-28). Commit fix: tokens reads transcripts newest first; remove dead code (rebased from fix/tokens-dead-code). Released with scripts/release.sh 0.4.6.
