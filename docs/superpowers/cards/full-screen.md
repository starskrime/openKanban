# Scratchpad: Web board uses the full screen

## Card line

- **Web board uses the full screen** (asked 2026-11-28) — user: "Also, that UI browser, that UI, the command board, it doesn't use all screen. It's just stuck in the middle. Like we have a lot of screen which you can use, but it just uses, you know, small area on the middle. So have these tickets and work on it.". Size: small. Phase: build. Branch: feat/full-screen. Scratchpad: `docs/superpowers/scratchpads/full-screen.md`.
  Prompt: Full screen layout: make the web board use the whole browser width instead of sitting in a small centred area, so wide screens are actually used. Scope: page layout and CSS only, covering the header and the four columns Backlog, Doing, Blocked and Shipped. Keep it usable on narrow screens. Done when, on a wide screen, the columns stretch across the window with no large empty side margins, and nothing breaks or overflows at smaller widths.

## Card

user: "Also, that UI browser, that UI, the command board, it doesn't use all screen. It's just stuck in the middle. Like we have a lot of screen which you can use, but it just uses, you know, small area on the middle. So have these tickets and work on it." (asked 2026-11-28). Size: small (CSS layout). Spec/plan: none.

## Prompt

Full screen layout: make the web board use the whole browser width instead of sitting in a small centred area, so wide screens are actually used. Scope: page layout and CSS only, covering the header and the four columns Backlog, Doing, Blocked and Shipped. Keep it usable on narrow screens. Done when, on a wide screen, the columns stretch across the window with no large empty side margins, and nothing breaks or overflows at smaller widths.

## Done

- b690ad4 — why: the user saw the board stuck in the middle of a wide screen; .page--board has no max-width, 24 px padding (12 on phones), panel-open 4-column breakpoint 1800 px. Browser: no horizontal overflow 375-2560. Task review pass, final review ready.

## Decisions

- my call: board page uses the full window width (small side padding 16-24 px); the four columns share the width equally on wide screens (grid auto columns, min 260 px), 2x2 below ~1100 px, stacked below 600 px (existing breakpoints). Setup page keeps its readable narrow width (the card is about the command board).
- my call: no unit test (CSS only); evidence = screenshots; review + final review still run.
- my call: release v0.11.0.

## Open findings

none

## Tests

selftest must still pass (no code change expected).

## External state

v0.10.0 released. Live board restarted on v0.10.0.

## Notes

- Subagent rules: NEVER pkill/killall; never board.py serve/serve stop from the worktree or main checkout; browser checks only on a throwaway copy with its own git init, killed by pid. No `timeout` binary.
- Next cards touch the same files (modal, card buttons): keep the change CSS-only.

## Release

v0.11.0 (2026-11-28). Commit feat: the web board uses the full window width (b690ad4, rebased). Released with scripts/release.sh 0.11.0; cleaned with board.py cleanup.
