# Scratchpad: agents not updating the ticket accordingly, i want

## Card line

- **agents not updating the ticket accordingly, i want** (asked 2026-11-29) — user: "agents not updating the ticket accordingly, i want ticket to be updated realtime and to always see latest progress on what is done and what is still pending ticket". Size: small. Phase: build. Branch: `feat/live-progress`. Scratchpad: `docs/superpowers/scratchpads/live-progress.md`.
  Prompt: Make agents keep the card's ticket updated in realtime so the board's card window always shows the latest progress, what is done and what is still pending (Step, Done, Next action, Open findings, Steps), including on project cards where per-task progress now lives only in the git-ignored SDD ledger and the plan task list that the board never shows; keep the lead's checkpoint-only scratchpad commits from leaving the card stale between checkpoints; do not create or mark per-task sub-tickets, since a separate backlog card already covers that; check by running a card and watching the board's card window update as work is done and as items remain pending, without waiting for a checkpoint.

## Card

user: "agents not updating the ticket accordingly, i want ticket to be updated realtime and to always see latest progress on what is done and what is still pending ticket" (asked 2026-11-29). Size: small.

## Steps

none

## Done

- [x] SKILL.md + flows: live checklist rule — 932e89e
- [x] Web card window refreshes while open; checkboxes and "x of y done" on the window and the tile — 932e89e
- [x] Selftests (exact counts, board states, wording) — 932e89e
- [x] One review (sonnet) + one fix round — 74be7ef (refresh keeps selection and focus; Done keeps its order)
- [x] Lead ran the tests on 1ab4168 (selftest, node --check, validate, 36/36); shipped v0.30.0

## Decisions

- my call: Size small — the board already reads the scratchpad from disk (pane_data board.py:758, card story ~:2140) and the page polls every 10 s (board.js:136); the gaps are the lead's habit and the open card window not refreshing / no checklist view.
- my call: no per-task sub-tickets (a separate card covers that); the checklist lives in the scratchpad's Done.
- my call: the lead writes the checklist on disk without a commit (checkpoint commits stay, v0.27.0); the board shows the file as it is on disk.

## Open findings

Not tried in a browser: the refresh guards and the mixed-Done rendering are covered by text asserts only.

## Tests

selftest passed; node --check clean; validation passed; 36/0 — on 1ab4168 (lead)

## External state

none

## Notes

- board.js mdSection(:1036) renders Done via markdown(); stepsBlock(:1038) unrelated (steps off by default since v0.28.1).

## Evidence

- Tests: `selftest; node --check; plugin validate; plugin test` -> selftest passed; node --check clean; validation passed; 36 tests 0 fail on 1ab4168 (on 1ab4168)
- Diff: 8 files changed, 73 insertions(+), 8 deletions(-)
- Commits: 1ab4168 fix: live refresh keeps selection and focus; Done keeps its order; a5cc46e feat: live progress checklist on the card
- Open findings: none
- [x] always see what is done and pending — Done as a checklist with x of y done on the card window and the tile
- [x] updated realtime — open card window refetches on the poll; lead writes the checklist on disk after every report (SKILL.md)

## Retro

- Slowed us: 3 agents (implementer, review, one fix round); the review caught the live refresh wiping a text selection.
- Fix waves: 1
- Open findings at ship: Not tried in a browser: the refresh guards and the mixed-Done rendering are covered by text asserts only.

## Release

v0.30.0, 2026-11-29, commits 932e89e..1ab4168
