# Scratchpad: Edit and remove buttons on the card itself

## Card line

- **Edit and remove buttons on the card itself** (asked 2026-11-28) — user: "And also that edit and remove buttons should be on ticket itself, not on thing which will open like a big screen, like a pop-up or window, like a modal window. So have these tickets and work on it.". Size: small. Phase: build. Branch: feat/card-buttons. Scratchpad: `docs/superpowers/scratchpads/card-buttons.md`.
  Prompt: Edit and remove on the card: put Edit and Remove buttons directly on each card tile in the board, not inside the details pop-up or modal. Scope: Backlog and Blocked cards, next to the existing To top, Block and Unblock buttons, with Edit for the title and prompt and Remove deleting the card, and remove them from the details view. Keep the existing keyboard buttons and drag and drop working. Done when the user can edit or remove a Backlog or Blocked card straight from its tile without opening any panel or modal.

## Card

user: "And also that edit and remove buttons should be on ticket itself, not on thing which will open like a big screen, like a pop-up or window, like a modal window. So have these tickets and work on it." (asked 2026-11-28). Size: small (page only; /api/edit and /api/remove exist since v0.8.0). Spec/plan: none.

## Prompt

Edit and remove on the card: put Edit and Remove buttons directly on each card tile in the board, not inside the details pop-up or modal. Scope: Backlog and Blocked cards, next to the existing To top, Block and Unblock buttons, with Edit for the title and prompt and Remove deleting the card, and remove them from the details view. Keep the existing keyboard buttons and drag and drop working. Done when the user can edit or remove a Backlog or Blocked card straight from its tile without opening any panel or modal.

## Done

- 27dc8a1 — why: the user wants Edit and Remove on the ticket, not in the pop-up; inline tile forms, panel buttons removed.
- 9de49d4 — why: final review: focus lost after Save, drag with an open form stuck its buttons; plus no-change Save, aria name, compact buttons.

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

v0.13.0 (2026-11-28). Commits: feat: Edit and Remove on the card itself (27dc8a1), fix: card buttons keep focus… (9de49d4), rebased 00aa85b. Released with scripts/release.sh 0.13.0; cleaned with board.py cleanup.
