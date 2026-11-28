# Scratchpad: Release command matching while paused

## Card
user: "yes, add audit findings as backlog cards" (asked 2026-11-28). Audit: docs/audits/2026-11-28-repo-audit.md, findings 10 and 11. Size: small. Spec/plan: none (small).

## Prompt
Fix release command matching while paused. Case one: release_commands set to the string npm publish is walked letter by letter, so nearly every Bash command, including board.py resume, is blocked; fix with a not-a-list check that uses an empty list. Case two: git merge-base is wrongly blocked and git -C with a quoted directory then push is missed; fix with (push|merge)(?![\w-]) and a quoted value allowed after -C and -c. Smallest fix, stdlib only, selftest lines in board.py selftest for each case.

## Branch
fix/release-matching

## Worktree
.claude/worktrees/release-matching

## Head
none yet

## Step
6 Build (small: tests role then one implementer)

## Done
none

## In flight
none

## Next action
Tests role writes failing selftests for findings 10 and 11.

## Decisions
- my call: Size small (release_pattern + RELEASE regex + selftest). Release v0.4.5.

## Open findings
none

## Tests
command: python3 skills/kanban/board.py selftest

## External state
v0.4.4 released.

## Notes
- Subagent rules: NEVER pkill/killall; never board.py serve/serve stop from the worktree or main checkout. No `timeout` binary.

## Release
none yet

## Ledger
none
