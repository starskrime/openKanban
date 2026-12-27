# Scratchpad: Count lines too

## Card
- **Count lines too** (asked 2026-12-27) — user: "words.py should take --lines and print the number of lines instead of words, with a test; an empty file has 0 lines". Size: ?. Spec: none. Plan: none. Not on main's backlog.md as of 2026-12-27 (no card line found; the card's commits 5e350bd and later are not in this repo).

## Branch
none

## Worktree
none

## Head
none

## Step
3 Size (blocked: card not on the board)

## Steps
none

## Done
- [ ] Size: write Size and Accept items on the card
- [ ] Plan: write ## Plan
- [ ] Build: `--lines` flag in words.py with a test; empty file gives 0

## In flight
none

## Next action
Put the card "Count lines too" on main's backlog.md (board.py add, or the Lead's brief), then size it (step 3): write `Size:` and `Accept:` on the card, then `## Plan` here.

## Decisions
none

## Open findings
none

## Tests
none run yet. Project command: `python3 -m unittest -q` (from CLAUDE.md and config).

## External state
none; nothing pushed or released.

## Notes
- words.py:1-7 — `count(text)` returns `len(text.split())`; `__main__` reads `sys.argv[1]` and prints `count(...)`. No argparse yet. (Not checked in this repo on 2026-12-27; the file was not located here.)
- test_words.py:1-7 — one test, `test_count`, asserts `count("a b") == 2`.
- Lines to count: `text.count("\n")` misses a last line without a trailing newline, so count lines with `len(text.splitlines())`.
- Empty file must give 0 lines (user's words).
- Card absent from main: `board.py gate count-lines-too` refused ("no card in flight with the slug count-lines-too"); only in-flight card is a-card-cannot-run-away-with-tokens (QA).

## Release
none
