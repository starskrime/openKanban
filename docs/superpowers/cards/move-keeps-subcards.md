# Scratchpad: Web move keeps a card's sub-cards

## Card line

- ~~**Web move keeps a card's sub-cards**~~ (asked 2026-11-28) — user: "yes, add audit findings as backlog cards". Size: small. Phase: review. Branch: fix/move-keeps-subcards. Scratchpad: `docs/superpowers/scratchpads/move-keeps-subcards.md`. Audit: `docs/audits/2026-11-28-repo-audit.md`, finding 6.
  Prompt: Stop the web move from leaving sub-cards behind. Case: a loose-list card, A with a note line, a blank line, then an indented Sub card. Moving A to Blocked copies only the first two lines, so Sub stays in Backlog with no parent and vanishes from the board. Fix: in move_card, extend the block over blank lines when the next non-blank line is indented, as cards() does. Smallest fix, stdlib only, one board.py selftest move with a blank line inside the card.

## Card

user: "yes, add audit findings as backlog cards" (asked 2026-11-28). Audit: docs/audits/2026-11-28-repo-audit.md, finding 6. Size: small. Spec/plan: none (small).

## Prompt

Stop the web move from leaving sub-cards behind. Case: a loose-list card, A with a note line, a blank line, then an indented Sub card. Moving A to Blocked copies only the first two lines, so Sub stays in Backlog with no parent and vanishes from the board. Fix: in move_card, extend the block over blank lines when the next non-blank line is indented, as cards() does. Smallest fix, stdlib only, one board.py selftest move with a blank line inside the card.

## Done

- tests + fix 9f5d6e0 — why: card_block() is one rule for a card's extent in Board.cards() and move_card, so a web move never leaves indented lines behind after a blank line. selftest passed.

## Decisions

- my call: Size small (move_card block boundaries + selftest). Release v0.4.3.
- my call: one block rule shared by move_card (all paths incl. `before`) and Board.cards(), so they cannot disagree again (T4 review of v0.4.0 noted the same gap).

## Open findings

- Nice (older, not this card): moving the top card to top / last to bottom from a stale page fails with 'nothing to commit' (board.py ~1252); moved to the Audit small items card.

## Tests

command: python3 skills/kanban/board.py selftest

## External state

v0.4.2 released.

## Notes

- Subagent rules: NEVER pkill/killall; never board.py serve/serve stop from the worktree or main checkout. No `timeout` binary.

## Release

v0.4.3 (2026-11-28). Commit fix: web moves keep a card's indented lines after a blank line (rebased from fix/move-keeps-subcards). Released with scripts/release.sh 0.4.3.
