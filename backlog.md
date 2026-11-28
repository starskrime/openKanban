# Backlog

Board: running

## Doing

- **Browser pages UI/UX review and redesign** (asked 2026-11-28) — user: "I want you to first understand the whole project, and then we need to improve the UI and UX of the pages of which opens in browser. For example, Kanban board, or for browser Kanban setup. That was just go over, review it, make a UX UI is correct, and this solution is correct. It follows best practices, and work on a good design of this.". Size: project. Phase: build, task 1 of 8. Branch: browser-pages-ux. Spec: `docs/superpowers/specs/2026-11-28-browser-pages-ux-design.md`. Plan: `docs/superpowers/plans/2026-11-28-browser-pages-ux.md`. Scratchpad: `docs/superpowers/scratchpads/browser-pages-ux.md`.
  Prompt: First understand the whole kanban plugin (board.py, how it serves pages, the commands and skills around it, and what each page is for), then review and improve every page that opens in the browser, with the live kanban board (board.py serve) and the setup page (board.py serve --setup) as the main examples. Check each page for UI and UX correctness and for whether the underlying solution is correct and works as intended. Fix what is wrong or weak so the pages follow web UI and UX best practices (clear hierarchy, readable layout, usable controls, sensible states, accessibility) and have a good, coherent design. Done when every browser page has been reviewed, the problems found are fixed, and each page loads and works in the browser.

## Backlog

- **Board pane mod (/kanban-board)** (asked 2026-11-28) — user: "later: a pane that shows the board beside the chat, and a compact /kanban-status". Size: ?. Phase: intake. HOLD: left out of 0.1.0.


## Blocked

## Shipped

v0.2.0 (2026-11-28): models per role (native or subagent), the setup page and live board in the browser, the prompt optimizer, and `/kanban update` with a daily update check. v0.1.0 (2026-11-28): the plugin, `/kanban setup` and the framework flows.