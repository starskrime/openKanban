# Scratchpad: Act on held cards from the web board

## Card line

- **Act on held cards from the web board** (asked 2026-11-28) — user: "Another feature in UI, I see some cards like has like a yellow tag, like a held proposal, remove this whole to build. But in web, I don't have any ability to do anything with that ticket, you know. So we need to think about some button or something on the ticket, so we can, you know, I can answer to this hold or propose something or add something. So that's a trick here. So have these tickets and work on it.". Size: small. Phase: build. Branch: feat/held-card-actions. Scratchpad: `docs/superpowers/scratchpads/held-card-actions.md`.
  Prompt: Held cards on the web board: add a control on each Held card in the web board so the user can answer the HOLD, propose something, or add to it, and then release it to be built. Scope: web board UI plus the server action behind it, so a HOLD can be changed from the page, since today the page cannot change a HOLD. Keep the rule that the board never picks a HOLD card until the HOLD is removed or answered. Done when the user can open a Held card, write a reply or proposal, and either keep it held with the note saved or release it, and the yellow Held badge and board behavior update to match.

## Card

user: "Another feature in UI, I see some cards like has like a yellow tag, like a held proposal, remove this whole to build. But in web, I don't have any ability to do anything with that ticket, you know. So we need to think about some button or something on the ticket, so we can, you know, I can answer to this hold or propose something or add something. So that's a trick here. So have these tickets and work on it." (asked 2026-11-28). Size: small. Spec/plan: none (small).

## Prompt

Held cards on the web board: add a control on each Held card in the web board so the user can answer the HOLD, propose something, or add to it, and then release it to be built. Scope: web board UI plus the server action behind it, so a HOLD can be changed from the page, since today the page cannot change a HOLD. Keep the rule that the board never picks a HOLD card until the HOLD is removed or answered. Done when the user can open a Held card, write a reply or proposal, and either keep it held with the note saved or release it, and the yellow Held badge and board behavior update to match.

## Done

- failing tests for POST /api/hold (uncommitted in the worktree).

## Decisions

- my call: a "Respond" button on every Held tile (Backlog/Blocked) opens an inline form on the tile: textarea "Your reply or proposal" + [Save note] (keeps HOLD) + [Release to build] (removes HOLD; note optional) + [Cancel].
- my call: POST /api/hold {slug, title, note, release}: note sanitised (one line, no `"`, max 1000) and stored as an indented line `  Note (you, YYYY-MM-DD): <text>` right after the card's first line / Prompt line (never inside the verbatim quote; the first line keeps the fields). release=true removes the `HOLD: …` clause from the first line (up to its sentence end). Same column/current-title/dirty checks as /api/edit (409 "The board changed"); refuses non-held cards for release (400) and Doing/Shipped (400).
- my call: events "noted <title>" / "released <title>" reach Claude; card_story shows Notes in the panel/modal.
- my call: ships as v0.10.0 (the rename shipped as v0.9.0 on 2026-11-28 after the user said "you do everything").

## Open findings

- Accepted: a held card without the usual `"… Size:` pattern makes hold_card raise AttributeError instead of a friendly error (edge case; never produced by intake).

## Tests

command: python3 skills/kanban/board.py selftest

## External state

v0.8.0 released; v0.9.0 (openKanban rename) released; GitHub repo is starskrime/openKanban; origin updated. Local folder rename left to the user (session runs inside it).

## Notes

- Subagent rules: NEVER pkill/killall; never board.py serve/serve stop from the worktree or main checkout; browser checks only on a throwaway copy with its own git init, killed by pid. No `timeout` binary.
- Ship flow: rebase, rerun tests, "Tests passed: <cmd> on <sha>", ff, push (release.sh), `python3 skills/kanban/board.py cleanup <branch>`.

## Release

v0.10.0 (2026-11-28). Commits: feat: respond to held cards…, fix: releasing a held card never touches your words…, test: note-order… (rebased onto the openKanban rename; selftest passed on 463e0e4). Released with scripts/release.sh 0.10.0; cleaned with board.py cleanup.
