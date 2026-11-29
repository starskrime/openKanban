# Scratchpad: Add button on the Backlog column

## Card
user: ": add add button on web kanban board on top of backlog column which will add ticket to backlog" (asked 2026-11-28). Size: small (page + one API). Moved to the top of Backlog by the user on the web board.

## Prompt
Add an Add button at the top of the Backlog column on the web board that adds a new card to the Backlog. It opens an inline form where the user types their words, kept verbatim as the card's user quote, plus a title. Write the card in the same format as /kanban backlog add (title, asked date, user quote verbatim, Size: ?, Phase: intake) at the bottom of Backlog, commit it to backlog.md so it reaches Claude as a web board change and the prompt optimizer can run, and add no new page. Done when clicking Add, entering words and a title, and saving shows the new card in Backlog and Claude receives it.

## Branch
feat/add-button

## Worktree
.claude/worktrees/add-button

## Head
none yet

## Step
6 Build

## Done
none

## In flight
none

## Next action
Implementer: Add button + inline form + /api/add + board.py add helper + SKILL.md event handling.

## Decisions
- my call: an `Add` button (with + icon, aria-label Add a card to Backlog) in the Backlog column header; it opens an inline form at the top of the column (same pattern as the tile Edit form): textarea Your words (required, autofocus) and input Title (optional; placeholder says it is made from your words when empty), Add / Cancel, Enter in the title submits, Ctrl/Cmd+Enter in the textarea submits, Esc cancels, inline errors, focus returns to the Add button; one form open at a time.
- my call: POST /api/add {title, words} (X-Token and the other API checks) → board.py `add_card(title, words)` shared with a new terminal command `board.py add <words> [--title T]`: writes `- **<title>** (asked <today>) — user: "<words>". Size: ?. Phase: intake.` at the bottom of `## Backlog` with save_board (board-line safe, its own commit `backlog.md: card — <title> (web)`); newlines in words become spaces; words kept verbatim otherwise; title made from the first ~8 words when empty, trimmed, no `**`, no newlines; duplicate title refused (409) so other title-based actions stay unambiguous; empty words refused; length cap (words 4000, title 120). Event `added "<title>"` like the other web events.
- my call: SKILL.md: when "Changed on the web board: added …" arrives, run the Prompt optimizer on that card (when prompt_optimizer is on) exactly as for `/kanban backlog add`, then go back to where it was; the card waits its turn.
- my call: release v0.18.0.

## Open findings
none

## Tests
selftest: add_card writes the exact line at the bottom of Backlog; title derived; duplicate refused; empty refused; newline flattening; /api/add needs the token; event recorded; the board line untouched.

## External state
v0.17.0 released.

## Notes
- Subagent rules: NEVER pkill/killall; never board.py serve/serve stop from the worktree or main checkout; browser checks only on a throwaway copy with its own git init, killed by pid. No `timeout` binary.

## Release
none yet

## Ledger
none
