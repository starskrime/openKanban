# Scratchpad: Edit and remove buttons on the card itself

## Card
user: "And also that edit and remove buttons should be on ticket itself, not on thing which will open like a big screen, like a pop-up or window, like a modal window. So have these tickets and work on it." (asked 2026-11-28). Size: small (page only; /api/edit and /api/remove exist since v0.8.0). Spec/plan: none.

## Prompt
Edit and remove on the card: put Edit and Remove buttons directly on each card tile in the board, not inside the details pop-up or modal. Scope: Backlog and Blocked cards, next to the existing To top, Block and Unblock buttons, with Edit for the title and prompt and Remove deleting the card, and remove them from the details view. Keep the existing keyboard buttons and drag and drop working. Done when the user can edit or remove a Backlog or Blocked card straight from its tile without opening any panel or modal.

## Branch
feat/card-buttons

## Worktree
.claude/worktrees/card-buttons

## Head
none yet

## Step
6 Build (page only: implementer + browser check; server tests unchanged)

## Done
none

## In flight
none

## Next action
Implementer: Edit/Remove on Backlog/Blocked tiles, inline on the tile; remove them from the details view.

## Decisions
- my call: Edit opens an inline form on the tile (like Block… and Respond): title input + prompt textarea, Save/Cancel, Enter saves the title, Esc cancels, inline errors; sends /api/edit with slug + `was`. Remove asks inline on the tile ("Remove <title>? Git history keeps it." [Remove] [Keep]) and sends /api/remove with slug, title, from.
- my call: the details view (panel now, modal next card) no longer has Edit/Remove; it keeps the read-only words note.
- my call: only one inline form open per tile; poll redraw paused while a form is open (existing pattern).
- my call: release v0.13.0.

## Open findings
none

## Tests
selftest must still pass (server unchanged); browser check is the page test.

## External state
v0.12.0 released.

## Notes
- Subagent rules: NEVER pkill/killall; never board.py serve/serve stop from the worktree or main checkout; browser checks only on a throwaway copy with its own git init, killed by pid. No `timeout` binary.
- Next card: Card details in a modal window (also board.js): keep the change contained.

## Release
none yet

## Ledger
none
