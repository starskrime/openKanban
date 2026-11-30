# Scratchpad: Fix board.py tokens

## Card line

- **Fix board.py tokens** (asked 2026-11-29) — user: "lets impl 1,3,5 and i am till not thinking this only issues on slownes of development". Size: small. Phase: build. Branch: `fix/tokens`. Scratchpad: `docs/superpowers/scratchpads/tokens.md`. Research: `docs/research/2026-11-29-slowness-root-causes.md`.
  Prompt: Fix board.py tokens so you can see per-model cost per card
  Accept: board.py tokens finds a session started with /kanban:kanban (this repo's real transcripts); it prints per-model tokens for the lead and the agents; with --card it prints the cost of each card's agents per model

## Card

user: "lets impl 1,3,5 and i am till not thinking this only issues on slownes of development" (item 5: fix board.py tokens so you can see per-model cost per card). Asked 2026-11-29. Size: small. Kind: bug.

## Steps

none

## Done

- [x] tokens finds /kanban:kanban sessions; per-card cost (--card); lead average context line — e51967c
- [x] One review (sonnet) + one fix round — 6e50c9a (card regex: other 97 -> 2; intake bucket)
- [x] Targeted checks in QA (selftest_tokens + real tokens runs); full suite in release.sh; shipped v0.33.2

## Decisions

- Root cause (verified): last_kanban_session (board.py:4486-4503) looks for the literal `<command-name>/kanban</command-name>`; the plugin command is recorded as `/kanban:kanban`, so no session matches.
- my call: per card = each subagent attributed to a card by its dispatch description (`Card <slug>: …`, `card:<slug>:`) from the subagent's meta file, falling back to the brief's card line; unattributed agents listed as "other".
- my call: no prompt optimizer for this card — the item text is already a precise prompt; saves an agent (the user's token concern).

## Open findings

none

## Tests

none

## External state

none

## Notes

- Research: docs/research/2026-11-29-slowness-root-causes.md (scripts in docs/ideas/*.py measure the same data).

## Evidence

- Tests: `targeted: selftest_tokens; board.py tokens / tokens --card on real transcripts (full suite runs in release.sh)` -> selftest_tokens passed; tokens found session 106d23df; --card: other 2, intake 26, no mismatch (on 4351316)
- Diff: 1 file changed, 93 insertions(+), 4 deletions(-)
- Commits: 4351316 fix: tokens maps every card description; intake bucket; 48e6fd7 fix: tokens finds /kanban:kanban sessions; per-card cost
- Open findings: none
- [x] finds a /kanban:kanban session — real run found 106d23df
- [x] per-model tokens for lead and agents — lead opus 633.7M 71%, agents sonnet 180.9M
- [x] --card prints each card's cost per model — card rows per model; other 2 of ~400 agents

## Retro

- Slowed us: 3 agents (implementer, review, one fix round); QA used targeted checks only, no full suite.
- Fix waves: 1
- Open findings at ship: none

## Release

v0.33.2, 2026-11-29: board.py tokens finds /kanban:kanban sessions again and --card shows each card's cost per model
