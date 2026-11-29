# Scratchpad: Add button on the Backlog column

## Card line

- **Add button on the Backlog column** (asked 2026-11-28) — user: ": add add button on web kanban board on top of backlog column which will add ticket to backlog". Size: small. Phase: build. Branch: feat/add-button. Scratchpad: `docs/superpowers/scratchpads/add-button.md`.
  Prompt: Add an Add button at the top of the Backlog column on the web board that adds a new card to the Backlog. It opens an inline form where the user types their words, kept verbatim as the card's user quote, plus a title. Write the card in the same format as /kanban backlog add (title, asked date, user quote verbatim, Size: ?, Phase: intake) at the bottom of Backlog, commit it to backlog.md so it reaches Claude as a web board change and the prompt optimizer can run, and add no new page. Done when clicking Add, entering words and a title, and saving shows the new card in Backlog and Claude receives it.

## Card

user: ": add add button on web kanban board on top of backlog column which will add ticket to backlog" (asked 2026-11-28). Size: small (page + one API). Moved to the top of Backlog by the user on the web board.

## Prompt

Add an Add button at the top of the Backlog column on the web board that adds a new card to the Backlog. It opens an inline form where the user types their words, kept verbatim as the card's user quote, plus a title. Write the card in the same format as /kanban backlog add (title, asked date, user quote verbatim, Size: ?, Phase: intake) at the bottom of Backlog, commit it to backlog.md so it reaches Claude as a web board change and the prompt optimizer can run, and add no new page. Done when clicking Add, entering words and a title, and saving shows the new card in Backlog and Claude receives it.

## Done

- Add button, /api/add, board.py add — 7f6caa9 — why: the user wants to add tickets from the web board.
- fix wave — 3f06b81 — why: final review: non-Latin titles refused as duplicates; --title only last; Add silent with another form open.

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

## Evidence

- Tests: `python3 skills/kanban/board.py selftest; node --check board.js; claude plugin test .` -> board.py: selftest passed; 12 tests 0 fail (on 3f06b81)
- Diff: 7 files changed, 142 insertions(+), 2 deletions(-)
- Commits: 3f06b81 fix: add accepts non-Latin titles, --title anywhere; 7f6caa9 feat: Add button on the Backlog column
- Open findings: none
- [x] Add at the top of Backlog opens an inline form for words and a title — browser check ab-1280.png, ab-375.png
- [x] the card is written in the /kanban backlog add format at the bottom of Backlog and reaches Claude — selftest add_card + /api/add + event; final review parse-back probes

## Release

v0.18.0 (2026-11-28): 7f6caa9..3f06b81. scripts/release.sh 0.18.0.
