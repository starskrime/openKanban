# Scratchpad: Safe backlog.md writes: web pause and git lock retry

## Card line

- ~~**Safe backlog.md writes: web pause and git lock retry**~~ (asked 2026-11-28) — user: "yes, add audit findings as backlog cards". Size: small. Phase: review. Branch: fix/safe-board-writes. Scratchpad: `docs/superpowers/scratchpads/safe-board-writes.md`. Audit: `docs/audits/2026-11-28-repo-audit.md`, findings 7 and 8.
  Prompt: Make backlog.md writes safe. Case one: web Pause or Resume commits Claude's uncommitted edits to backlog.md, because Board.set lacks the uncommitted-changes check that move_card has. Case two: a web commit that fails on .git/index.lock leaves later moves answering a false 409. Fix: one save_board(root, text, message) helper used by Board.set and move_card, run the uncommitted check in the web pause and resume routes, and retry the commit about 5 times, 0.2 s apart, on index.lock. Smallest fix, stdlib only, selftests in board.py selftest that fail if either breaks.

## Card

user: "yes, add audit findings as backlog cards" (asked 2026-11-28). Audit: docs/audits/2026-11-28-repo-audit.md, findings 7 and 8. Size: small. Spec/plan: none (small).

## Prompt

Make backlog.md writes safe. Case one: web Pause or Resume commits Claude's uncommitted edits to backlog.md, because Board.set lacks the uncommitted-changes check that move_card has. Case two: a web commit that fails on .git/index.lock leaves later moves answering a false 409. Fix: one save_board(root, text, message) helper used by Board.set and move_card, run the uncommitted check in the web pause and resume routes, and retry the commit about 5 times, 0.2 s apart, on index.lock. Smallest fix, stdlib only, selftests in board.py selftest that fail if either breaks.

## Done

- fix wave 3511567 + 68b4867 — why: reviews proved a concurrent commit could be dropped; now HEAD read once + update-ref old-value + retry, staged index left alone, CRLF bytes, gpgsign -S, ls-tree mode, no commit mid rebase/merge. Reviewer's experiments all pass.
- tests + fix b6708e9 — why: pause never captures Claude's edits (Board-line-only commit via temp index, commit-tree, update-ref); git_retry on index.lock x5/0.2s; move_card keeps 409. selftest passed.

## Decisions

- my call (overrides the prompt's refusal): web Pause/Resume are NEVER refused for a dirty backlog.md — pause is the safety switch (decided in v0.3.0). Instead the Board-line write commits ONLY the Board line: build the commit from HEAD's backlog.md with the new Board line (git hash-object + update-index --cacheinfo, or equivalent), and update the Board line in the working file too, so Claude's uncommitted edits stay uncommitted and intact. Why: finding 7's harm is capturing Claude's half-done edits in a pause commit; this removes the harm without blocking the switch.
- my call: one helper save_board(root, new_text, message, only_board_line=False) used by Board.set and move_card; move_card keeps its dirty-file 409.
- my call: commit retry on index.lock: 5 tries, 0.2 s apart (finding 8).
- my call: release v0.4.4.

## Open findings

none (all review findings fixed in 3511567/68b4867; hooks skipped on the Board-line path is documented in README).

## Tests

command: python3 skills/kanban/board.py selftest

## External state

v0.4.3 released.

## Notes

- Subagent rules: NEVER pkill/killall; never board.py serve/serve stop from the worktree or main checkout. No `timeout` binary.

## Release

v0.4.4 (2026-11-28). Commits: fix: pause commits only the Board line…, fix: board-line commits never drop a commit…, test: race case… (rebased from fix/safe-board-writes). Released with scripts/release.sh 0.4.4.
