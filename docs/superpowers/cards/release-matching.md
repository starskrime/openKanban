# Scratchpad: Release command matching while paused

## Card line

- ~~**Release command matching while paused**~~ (asked 2026-11-28) — user: "yes, add audit findings as backlog cards". Size: small. Phase: review. Branch: fix/release-matching. Scratchpad: `docs/superpowers/scratchpads/release-matching.md`. Audit: `docs/audits/2026-11-28-repo-audit.md`, findings 10 and 11.
  Prompt: Fix release command matching while paused. Case one: release_commands set to the string npm publish is walked letter by letter, so nearly every Bash command, including board.py resume, is blocked; fix with a not-a-list check that uses an empty list. Case two: git merge-base is wrongly blocked and git -C with a quoted directory then push is missed; fix with (push|merge)(?![\w-]) and a quoted value allowed after -C and -c. Smallest fix, stdlib only, selftest lines in board.py selftest for each case.

## Card

user: "yes, add audit findings as backlog cards" (asked 2026-11-28). Audit: docs/audits/2026-11-28-repo-audit.md, findings 10 and 11. Size: small. Spec/plan: none (small).

## Prompt

Fix release command matching while paused. Case one: release_commands set to the string npm publish is walked letter by letter, so nearly every Bash command, including board.py resume, is blocked; fix with a not-a-list check that uses an empty list. Case two: git merge-base is wrongly blocked and git -C with a quoted directory then push is missed; fix with (push|merge)(?![\w-]) and a quoted value allowed after -C and -c. Smallest fix, stdlib only, selftest lines in board.py selftest for each case.

## Done

- fix wave 4583a70 — why: final review found (?i) patterns crashed the hook (blocking every Bash command, even on a running board) and match-all patterns blocked everything while paused; patterns now checked one by one, setup rejects broken or match-all ones, more push/merge forms caught.
- tests + fix 80d4b33 — why: a string release_commands blocked nearly every command while paused; merge-base was blocked and quoted -C push slipped through. New RELEASE: \bgh pr merge|\bgit(\s+-[Cc]\s+(?:"[^"]*"|'[^']*'|\S+)|\s+-\S+)*\s+(push|merge)(?![\w-]); non-list release_commands -> []. selftest passed.

## Decisions

- my call: Size small (release_pattern + RELEASE regex + selftest). Release v0.4.5.

## Open findings

- Accepted: release_match raises on a non-string command/root; its only caller passes str(command).

## Tests

command: python3 skills/kanban/board.py selftest

## External state

v0.4.4 released.

## Notes

- Subagent rules: NEVER pkill/killall; never board.py serve/serve stop from the worktree or main checkout. No `timeout` binary.

## Release

v0.4.5 (2026-11-28). Commits: fix: release matching while paused…, fix: user release patterns are checked one by one… (rebased from fix/release-matching). Released with scripts/release.sh 0.4.5.
