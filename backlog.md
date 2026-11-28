# Backlog

Board: running

## Doing

- **Browser pages UI/UX review and redesign** (asked 2026-11-28) — user: "I want you to first understand the whole project, and then we need to improve the UI and UX of the pages of which opens in browser. For example, Kanban board, or for browser Kanban setup. That was just go over, review it, make a UX UI is correct, and this solution is correct. It follows best practices, and work on a good design of this.". Size: project. Phase: build, task 1 of 8. Branch: browser-pages-ux. Spec: `docs/superpowers/specs/2026-11-28-browser-pages-ux-design.md`. Plan: `docs/superpowers/plans/2026-11-28-browser-pages-ux.md`. Scratchpad: `docs/superpowers/scratchpads/browser-pages-ux.md`.
  Prompt: First understand the whole kanban plugin (board.py, how it serves pages, the commands and skills around it, and what each page is for), then review and improve every page that opens in the browser, with the live kanban board (board.py serve) and the setup page (board.py serve --setup) as the main examples. Check each page for UI and UX correctness and for whether the underlying solution is correct and works as intended. Fix what is wrong or weak so the pages follow web UI and UX best practices (clear hierarchy, readable layout, usable controls, sensible states, accessibility) and have a good, coherent design. Done when every browser page has been reviewed, the problems found are fixed, and each page loads and works in the browser.

## Backlog

- **Board pane mod (/kanban-board)** (asked 2026-11-28) — user: "later: a pane that shows the board beside the chat, and a compact /kanban-status". Size: ?. Phase: intake. HOLD: left out of 0.1.0.
- **Agent-driven Jira-style web board: card details, flow, drag and drop** (asked 2026-11-28) — user: "I don't know you did or no, but also I realized actually in a browser that Kanban board actually not very interactive, you know, and not all information is here. Like I want to see like a Jira board, you know, like I click on it, I want to see what was a prompt inside of, you know, inside of the ticket, and what tasks happened, what AI decision did make, you know, that I can see the flow. And also I want to like a drag and drop between boards, not just a move. And also I want to see like a really inside of this tickets. Like I see, for example, ship it 1 line, but I don't see what was developed, why it's developed, what it fixed, you know. So just imagine this Kanban board actually it's a new way agent driven Jira board, which is user can click, but I don't want it to open multiple sites. Like everything should be like it's one page, and you're clicking on it, it opens like a small window on this in same view, and you're searching, you're clicking, you view, you're doing, you see everything. So what was the prompt, what he built, what's the release, what AI make a decision, what was the steps, why each step did it, you know, reason. So it will be like a nice, you know, that how to say, tool for the people to understand what's happening.". Size: ?. Phase: intake.


## Blocked

## Shipped

v0.2.0 (2026-11-28): models per role (native or subagent), the setup page and live board in the browser, the prompt optimizer, and `/kanban update` with a daily update check. v0.1.0 (2026-11-28): the plugin, `/kanban setup` and the framework flows.