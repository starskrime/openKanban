# Scratchpad: Act on held cards from the web board

## Card
user: "Another feature in UI, I see some cards like has like a yellow tag, like a held proposal, remove this whole to build. But in web, I don't have any ability to do anything with that ticket, you know. So we need to think about some button or something on the ticket, so we can, you know, I can answer to this hold or propose something or add something. So that's a trick here. So have these tickets and work on it." (asked 2026-11-28). Size: small. Spec/plan: none (small).

## Prompt
Held cards on the web board: add a control on each Held card in the web board so the user can answer the HOLD, propose something, or add to it, and then release it to be built. Scope: web board UI plus the server action behind it, so a HOLD can be changed from the page, since today the page cannot change a HOLD. Keep the rule that the board never picks a HOLD card until the HOLD is removed or answered. Done when the user can open a Held card, write a reply or proposal, and either keep it held with the note saved or release it, and the yellow Held badge and board behavior update to match.

## Branch
feat/held-card-actions

## Worktree
.claude/worktrees/held-card-actions

## Head
none yet

## Step
6 Build (small: tests role then one implementer)

## Done
none

## In flight
none

## Next action
Tests role writes failing selftests for POST /api/hold.

## Decisions
- my call: a "Respond" button on every Held tile (Backlog/Blocked) opens an inline form on the tile: textarea "Your reply or proposal" + [Save note] (keeps HOLD) + [Release to build] (removes HOLD; note optional) + [Cancel].
- my call: POST /api/hold {slug, title, note, release}: note sanitised (one line, no `"`, max 1000) and stored as an indented line `  Note (you, YYYY-MM-DD): <text>` right after the card's first line / Prompt line (never inside the verbatim quote; the first line keeps the fields). release=true removes the `HOLD: …` clause from the first line (up to its sentence end). Same column/current-title/dirty checks as /api/edit (409 "The board changed"); refuses non-held cards for release (400) and Doing/Shipped (400).
- my call: events "noted <title>" / "released <title>" reach Claude; card_story shows Notes in the panel/modal.
- my call: release v0.9.x numbering: this ships as v0.10.0 if the rename (v0.9.0) is still blocked — versions must stay ascending; release.sh refuses a lower version. If v0.9.0 is still unreleased at ship time, ship this as 0.9.0? No: the rename branch's CHANGELOG already claims [0.9.0]. my call: ship as 0.10.0 and the rename card's CHANGELOG entry is renumbered to the next free version when it ships.

## Open findings
none

## Tests
command: python3 skills/kanban/board.py selftest

## External state
v0.8.0 released; rename card (v0.9.0 prepared) blocked on the user's GitHub rename.

## Notes
- Subagent rules: NEVER pkill/killall; never board.py serve/serve stop from the worktree or main checkout; browser checks only on a throwaway copy with its own git init, killed by pid. No `timeout` binary.
- Ship flow: rebase, rerun tests, "Tests passed: <cmd> on <sha>", ff, push (release.sh), `python3 skills/kanban/board.py cleanup <branch>`.

## Release
none yet

## Ledger
none
