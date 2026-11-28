# Scratchpad: Edit and remove cards on the web board

## Card line

- ~~**Edit and remove cards on the web board**~~ (asked 2026-11-28) — user: "i also want to have abilityt to remove and edit ticket". Size: small. Phase: review. Branch: feat/edit-remove-cards. Scratchpad: `docs/superpowers/scratchpads/edit-remove-cards.md`.
  Prompt: Add editing and removing of cards to the local web board: in the card details panel, let the user edit a card's title and prompt, and add a remove action that deletes the card. Editing a title changes only the title, and editing the prompt changes only the Prompt line. The user's verbatim words stay as the untouched source of truth, shown but not editable. Both actions are committed to backlog.md and reach Claude as Changed on the web board. Claude runs Doing and Shipped cards, so removing one of those must not delete its worktree, branch, scratchpad or archived story on its own: either leave such a card alone or hand the removal to Claude as a change it acts on. Done when a card edited or removed on the page shows the change in backlog.md and on the board, and Doing and Shipped cards are never silently destroyed.

## Card

user: "i also want to have abilityt to remove and edit ticket" (asked 2026-11-28). Size: small. Spec/plan: none (small).

## Prompt

Add editing and removing of cards to the local web board: in the card details panel, let the user edit a card's title and prompt, and add a remove action that deletes the card. Editing a title changes only the title, and editing the prompt changes only the Prompt line. The user's verbatim words stay as the untouched source of truth, shown but not editable. Both actions are committed to backlog.md and reach Claude as Changed on the web board. Claude runs Doing and Shipped cards, so removing one of those must not delete its worktree, branch, scratchpad or archived story on its own: either leave such a card alone or hand the removal to Claude as a change it acts on. Done when a card edited or removed on the page shows the change in backlog.md and on the board, and Doing and Shipped cards are never silently destroyed.

## Done

- fix wave cb20e0d + 406a790 — why: final review reproduced wrong-card edits/removals with duplicate titles (incl. a Doing card) and stale slugs; now section-scoped lookup, current-title check (was/title), Shipped title clash, nested prompts untouched, stricter titles, from required.
- tests + feature 6e88945 — why: the user wants to edit and remove cards; /api/edit, /api/remove (Backlog/Blocked only), panel Edit/Remove with confirm, read-only words, README. Browser-checked (scratchpad/er-*.png).
- test fix e3b1f5f — why: the remove event was never read before the pause checks. selftest passed. (v99 update-check failure only in the implementer's copy, not reproducible in the worktree.)

## Decisions

- my call: edit and remove only for Backlog and Blocked cards; Doing and Shipped are read-only in the panel with a one-line reason ("Claude is working on this card." / "Shipped cards are history."). No silent destruction of Doing or Shipped.
- my call: POST /api/edit {slug, title?, prompt?}: title must be non-empty, one line, no `**`, no `"`, max 120 chars, not equal to another card's title; rewrites only `**old**` on the card's first line. prompt: one line, `"` and newlines removed, max 1000 chars; replaces or adds the indented `  Prompt:` line; empty prompt removes it. The user's verbatim words are never edited.
- my call: POST /api/remove {slug, from}: removes the card's whole block (card_block); commit `backlog.md: <title> removed (web)`; the UI asks to confirm ("Remove <title>? This deletes the card from the board; git history keeps it.").
- my call: both refuse with the existing 409 on a dirty backlog.md and when the card is not in `from`/its column; both add an event ("edited <title>", "removed <title>") so Claude hears about it.
- my call: release v0.8.0.

## Open findings

none

## Tests

command: python3 skills/kanban/board.py selftest

## External state

v0.7.0 released.

## Notes

- Subagent rules: NEVER pkill/killall; never board.py serve/serve stop from the worktree or main checkout; browser checks only on a throwaway copy with its own git init, killed by pid. No `timeout` binary.
- Ship flow (v0.6.0): rebase, rerun tests, "Tests passed: <cmd> on <sha>", ff, push (release.sh), `python3 skills/kanban/board.py cleanup <branch>`.

## Release

v0.8.0 (2026-11-28). Commits: feat: edit and remove…, test: read the remove event…, fix: edit and remove target exactly the card you opened, test: …current slugs… (rebased from feat/edit-remove-cards). Released with scripts/release.sh 0.8.0; cleaned with board.py cleanup.
