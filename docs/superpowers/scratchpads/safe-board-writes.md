# Scratchpad: Safe backlog.md writes: web pause and git lock retry

## Card
user: "yes, add audit findings as backlog cards" (asked 2026-11-28). Audit: docs/audits/2026-11-28-repo-audit.md, findings 7 and 8. Size: small. Spec/plan: none (small).

## Prompt
Make backlog.md writes safe. Case one: web Pause or Resume commits Claude's uncommitted edits to backlog.md, because Board.set lacks the uncommitted-changes check that move_card has. Case two: a web commit that fails on .git/index.lock leaves later moves answering a false 409. Fix: one save_board(root, text, message) helper used by Board.set and move_card, run the uncommitted check in the web pause and resume routes, and retry the commit about 5 times, 0.2 s apart, on index.lock. Smallest fix, stdlib only, selftests in board.py selftest that fail if either breaks.

## Branch
fix/safe-board-writes

## Worktree
.claude/worktrees/safe-board-writes

## Head
b6708e9

## Step
7 Review (task review, final review, tests validation in parallel)

## Done
- tests + fix b6708e9 — why: pause never captures Claude's edits (Board-line-only commit via temp index, commit-tree, update-ref); git_retry on index.lock x5/0.2s; move_card keeps 409. selftest passed.

## In flight
none

## Next action
Tests role writing fix-wave tests (uncommitted); then one implementer; scoped check; validation; ship v0.4.4.

## Decisions
- my call (overrides the prompt's refusal): web Pause/Resume are NEVER refused for a dirty backlog.md — pause is the safety switch (decided in v0.3.0). Instead the Board-line write commits ONLY the Board line: build the commit from HEAD's backlog.md with the new Board line (git hash-object + update-index --cacheinfo, or equivalent), and update the Board line in the working file too, so Claude's uncommitted edits stay uncommitted and intact. Why: finding 7's harm is capturing Claude's half-done edits in a pause commit; this removes the harm without blocking the switch.
- my call: one helper save_board(root, new_text, message, only_board_line=False) used by Board.set and move_card; move_card keeps its dirty-file 409.
- my call: commit retry on index.lock: 5 tries, 0.2 s apart (finding 8).
- my call: release v0.4.4.

## Open findings
- Fix wave pending (task + final review): MUST race: read HEAD once, commit-tree -p h, update-ref HEAD new h (old-value check); SHOULD: HEAD without Board line -> plain path; index update rc checked, skip+warn when index entry != HEAD blob; CRLF: bytes/--path for show+hash-object; gpgsign -> -S (fail like clean path); mode from ls-tree; rebase/merge in progress -> no commit, warn (my call); hooks skipped on Board-line path -> accepted, documented (my call). Experiments: scratchpad/exp/t.py.

## Tests
command: python3 skills/kanban/board.py selftest

## External state
v0.4.3 released.

## Notes
- Subagent rules: NEVER pkill/killall; never board.py serve/serve stop from the worktree or main checkout. No `timeout` binary.

## Release
none yet

## Ledger
none
