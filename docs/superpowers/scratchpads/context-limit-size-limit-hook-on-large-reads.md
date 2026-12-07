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
c147c6c

## Step
7 QA

## Steps
none

## Done
- [x] size
- [x] build — 7bf3232
- [x] review — c147c6c
- [ ] tests
- [ ] ship

## In flight
none

## Next action
QA: rerun reads and groups, then rebase and ship.

## Decisions
- my call: Size small — why: hooks.py + hooks.json + one test, no new design; researcher found no drift.
- my call: binaries (NUL byte in first 8 KB) and `pages` reads pass — why: images/PDFs have their own Read handling and are not line floods.

## Open findings
- review (verdict: approve with one fix): skills/kanban/kanban/hooks.py:188 — a big .ipynb (JSON text, no NUL) or a text-only .pdf is refused, though Read renders those by cell/page and offset/limit does not apply; smallest fix: pass .ipynb/.pdf by extension. FIXED in c147c6c (test first).
- final review (verdict: pass, no findings): branch c147c6c meets Prompt and every Accept item (test_reads.py proves deny with graphify/offset/tail, ranged/small/binary/notebook pass); Read was never matched before, so no pause or lessons guard is lost; nothing extra added. Accept items otherwise met; heartbeat still runs; no lost safety rule.

## Tests
- `python3 board.py selftest reads groups` (skills/kanban) -> board.py: selftest passed (groups reads); red before the guard (Read fell through to Board()).

## External state
none

## Notes
Parallel with 3 sibling context-limit cards; they touch hooks.py, the Lead SKILL.md and card-lead SKILL.md, so rebase before ship. The thrash that motivated this: one oversized read made autocompact thrash 3 times.

## Release
none

## Ledger
none
