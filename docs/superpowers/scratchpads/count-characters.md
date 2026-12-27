# Scratchpad: Count characters

## Card
- **Count characters** (asked 2026-12-27) — user: "words.py should take --chars and print the number of characters". Size: ?. Split from "Count lines too" (HOLD). Accept: words.py --chars FILE prints the number of characters. Not on main's backlog.md (no card line found; the card's words and the held card's branch are not in this repo).

## Branch
none (`feat/count-lines-too` does not exist locally or on origin, so the worktree cannot be based on it)

## Worktree
none

## Head
none

## Step
3 Size (blocked: card not on the board, base branch missing; gate re-checked, still refused)

## Steps
none

## Done
- [x] Gate checked: `board.py gate count-characters` refused (exit 1)
- [x] Base branch checked: `feat/count-lines-too` absent locally and on origin
- [x] words.py / test_words.py checked: absent at repo root of main
- [ ] Size and accept
- [ ] Task 1 --chars
- [ ] Ship

## In flight
none

## Next action
Put the card "Count characters" on main's backlog.md (board.py add, or the Lead's brief), and make `feat/count-lines-too` exist (the held card's branch with Task 1 `--lines`, 81e41b1) or confirm it was never pushed. Then size the card (step 3): write `Size:` and `Accept:` on the card, isolate with `git worktree add -b feat/count-characters .claude/worktrees/count-characters feat/count-lines-too`, and build `--chars` test first.

## Decisions
- my call: base the branch on `feat/count-lines-too`, not main — why: `--lines` lives only there; the held card's branch carries Task 1.

## Open findings
none

## Tests
none run yet. Project command: `python3 -m unittest -q` (from CLAUDE.md and config).

## External state
none; nothing pushed or released.

## Notes
- `board.py gate count-characters` refused: "no card in flight with the slug count-characters (in flight: a-card-cannot-run-away-with-tokens)".
- words.py and test_words.py are not at the repo root of main (checked 2026-12-27).
- Tip of feat/count-lines-too at split time per the brief: 81e41b1 "Task 1: --lines" (not found in this repo).
- Sibling scratchpad: docs/superpowers/scratchpads/count-lines-too.md (blocked the same way).

## Release
none
