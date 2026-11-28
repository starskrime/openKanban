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
80d4b33

## Step
7 Review (task review, final review, tests validation in parallel)

## Done
- tests + fix 80d4b33 — why: a string release_commands blocked nearly every command while paused; merge-base was blocked and quoted -C push slipped through. New RELEASE: \bgh pr merge|\bgit(\s+-[Cc]\s+(?:"[^"]*"|'[^']*'|\S+)|\s+-\S+)*\s+(push|merge)(?![\w-]); non-list release_commands -> []. selftest passed.

## In flight
none

## Next action
In flight: task review + final review (real-world command shapes) + tests validation. Then ship v0.4.5.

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
