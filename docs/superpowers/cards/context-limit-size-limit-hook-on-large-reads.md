# Scratchpad: Context limit: size-limit hook on large reads

## Card line

- **Context limit: size-limit hook on large reads** (asked 2026-12-06) — user: "i did face with an issue. i did give a card which context did increase the limit of single agent. what can we do ? what options we have ? / agree with your recomendation". Size: small. Phase: intake. Scratchpad: `docs/superpowers/scratchpads/context-limit-size-limit-hook-on-large-reads.md`. Branch: `feat/context-limit-size-limit-hook-on-large-reads`.
  Prompt: In the plugin's PreToolUse hook, refuse a Read of a large file (over ~2000 lines or ~200 KB) without offset/limit, and tell the agent to use graphify and line ranges or pipe long Bash output through tail; done when a test shows a big unranged Read is refused and a ranged one passes.
  Accept: the PreToolUse hook refuses a Read without offset/limit of a text file over 2000 lines or 200 KB, naming graphify, line ranges and `| tail`; a ranged Read, a small file and a binary (image/PDF) pass; a selftest shows both

## Card

user: "i did face with an issue. i did give a card which context did increase the limit of single agent. what can we do ? what options we have ? / agree with your recomendation" Asked 2026-12-05. Size: small. Spec and plan: none (small card).

## Prompt

In the plugin's PreToolUse hook, refuse a Read of a large file (over ~2000 lines or ~200 KB) without offset/limit, and tell the agent to use graphify and line ranges or pipe long Bash output through tail; done when a test shows a big unranged Read is refused and a ranged one passes.

## Steps

none

## Done

- [x] size
- [x] build — 7bf3232
- [x] review — c147c6c
- [x] tests — 59facac
- [ ] ship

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

## Evidence

- Tests: `python3 board.py selftest reads groups` -> board.py: selftest passed (groups reads) (on 59facac)
- Diff: 5 files changed, 74 insertions(+), 2 deletions(-)
- Commits: 59facac hooks: let a large notebook or PDF through the Read guard; 3abcb3e hooks: refuse an unranged Read of a large text file
- Open findings: - review (verdict: approve with one fix): skills/kanban/kanban/hooks.py:188 — a big .ipynb (JSON text, no NUL) or a text-only .pdf is refused, though Read renders those by cell/page and offset/limit does not apply; smallest fix: pass .ipynb/.pdf by extension. FIXED in c147c6c (test first). - final review (verdict: pass, no findings): branch c147c6c meets Prompt and every Accept item (test_reads.py proves deny with graphify/offset/tail, ranged/small/binary/notebook pass); Read was never matched before, so no pause or lessons guard is lost; nothing extra added. Accept items otherwise met; heartbeat still runs; no lost safety rule.
- [x] the PreToolUse hook refuses a Read without offset/limit of a text file over 2000 lines or 200 KB, naming graphify, line ranges and | tail — test_reads.py: 2500-line and 210 KB files denied, reason has graphify/offset/tail
- [x] a ranged Read, a small file and a binary (image/PDF) pass — test_reads.py: offset/limit, 10-line file, PNG with NUL, .ipynb all return None
- [x] a selftest shows both — selftest reads passes on 59facac rebased on main

## Retro

- Slowed us: nothing slowed us; the brief needed the framework step name (requesting-code-review), not the phase name
- Fix waves: 0
- Open findings at ship: - review (verdict: approve with one fix): skills/kanban/kanban/hooks.py:188 — a big .ipynb (JSON text, no NUL) or a text-only .pdf is refused, though Read renders those by cell/page and offset/limit does not apply; smallest fix: pass .ipynb/.pdf by extension. FIXED in c147c6c (test first). - final review (verdict: pass, no findings): branch c147c6c meets Prompt and every Accept item (test_reads.py proves deny with graphify/offset/tail, ranged/small/binary/notebook pass); Read was never matched before, so no pause or lessons guard is lost; nothing extra added. Accept items otherwise met; heartbeat still runs; no lost safety rule.

## Release

The plugin's PreToolUse hook now refuses a Read of a whole text file over 2000 lines or 200 KB and points the agent to graphify, offset/limit and `| tail`; ranged reads, small files, binaries, notebooks and PDFs pass.
