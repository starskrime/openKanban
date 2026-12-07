# Scratchpad: Context limit: size-limit hook on large reads

## Card
user: "i did face with an issue. i did give a card which context did increase the limit of single agent. what can we do ? what options we have ? / agree with your recomendation" Asked 2026-12-05. Size: small. Spec and plan: none (small card).

## Prompt
In the plugin's PreToolUse hook, refuse a Read of a large file (over ~2000 lines or ~200 KB) without offset/limit, and tell the agent to use graphify and line ranges or pipe long Bash output through tail; done when a test shows a big unranged Read is refused and a ranged one passes.

## Branch
feat/context-limit-size-limit-hook-on-large-reads

## Worktree
.claude/worktrees/context-limit-size-limit-hook-on-large-reads

## Head
none

## Step
4 Build

## Steps
none

## Done
- [x] size
- [ ] build
- [ ] review
- [ ] tests
- [ ] ship

## In flight
none

## Next action
Build: Read guard in hooks.py hook(), add Read to hooks.json matcher, selftest in test_git_safety or test_board_basics.

## Decisions
- my call: Size small — why: hooks.py + hooks.json + one test, no new design; researcher found no drift.
- my call: binaries (NUL byte in first 8 KB) and `pages` reads pass — why: images/PDFs have their own Read handling and are not line floods.

## Open findings
none

## Tests
none

## External state
none

## Notes
Parallel with 3 sibling context-limit cards; they touch hooks.py, the Lead SKILL.md and card-lead SKILL.md, so rebase before ship. The thrash that motivated this: one oversized read made autocompact thrash 3 times.

## Release
none

## Ledger
none
