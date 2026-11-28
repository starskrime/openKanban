# Design: browser pages UI/UX redesign (v0.3.0)

Card: "Browser pages UI/UX review and redesign" (asked 2026-11-28). Review with every finding and line number: `docs/superpowers/specs/2026-11-28-browser-pages-ux-review.md` (B1–B11 bugs, U1–U12 UX). This design says which of those are fixed and how. Autonomous card: every assumption is marked **my call**.

## Intent
The user maintains this plugin and wants the two pages it opens in a browser (the live board, `board.py serve`; the setup page, `board.py serve --setup`) reviewed and made correct, following UI/UX best practice, with a good, coherent design. The pages are where a human watches or steers an autonomous run, so they must show at a glance what is happening, never lie about state, and never let a click do something surprising.

## Goals
1. Every bug B1–B10 fixed; B11 items fixed as listed below.
2. Every UX finding U1–U12 addressed as listed below.
3. One visual system for both pages: shared tokens, type, spacing, components, light and dark, AA contrast.
4. Each page loads and works in a real browser (checked by screenshot in light and dark, wide and 375 px).

## Non-goals
- No new board features beyond what the findings need (no drag and drop, no card editing, no reorder up/down: **my call**, the server only supports top/backlog/blocked moves and nobody asked for more).
- No undo for moves (**my call**: the move is a git commit; "Moved X to Blocked" feedback is enough).
- No ETag / long-poll (**my call**: single-flight + hidden-tab pause removes the waste at this load: one user, one tab).
- No `kanban.json` preview on setup (**my call**: the "What happens after Save" note covers the need).

## Anti-goals
- Any external request: no CDN, web font, analytics, or image host. Pages are plain files the stdlib server sends.
- A build step or a JS framework.
- Weakening the security model (loopback, Host allow-list, token, `textContent` only).
- Agent-facing text shown to the human (e.g. 'follow "Pause now" in SKILL.md').

## Constraints
- Python stdlib server in `skills/kanban/board.py`; pages in `skills/kanban/web/`. No dependencies.
- Same JSON API shape where possible; additions are fine, removals only where the page was the only consumer.
- `board.py selftest` must stay green and gain tests for each server change.
- Rules from the user's setup: ponytail (smallest change that fully solves it), graphify for navigation.

## Approaches
1. **Rewrite the two self-contained HTML files** (inline CSS/JS each). Smallest file count, but tokens and components are copied twice and the CSP must allow `unsafe-inline`.
2. **Shared static files** (**chosen**, my call): `web/app.css` (tokens + components, both pages), `web/board.js`, `web/setup.js`, and the two HTML files with no inline script or style. The server serves these few files by an explicit allow-list. Enables `Content-Security-Policy: default-src 'self'` and keeps one design system. Cost: a tiny static route.
3. A front-end framework with a build. Rejected: anti-goal (build step, dependencies) for ~2 small pages.

## Design system (both pages)
- System font stack; sizes 13/15/18/24 px; spacing scale 4/8/12/16/24/32; radius 8; one max width per page (board 1200, setup 760).
- Tokens on `:root` with a `prefers-color-scheme: dark` override: `--surface --surface-2 --ink --muted --line --accent --on-accent --ok --warn --danger --focus`. Every text/background pair at least 4.5:1 (large text 3:1) in both themes; the implementer checks each pair with a small contrast calculation and lists the ratios in the commit message.
- Colour is never the only signal: state uses icon (inline SVG) + text.
- Buttons: primary, secondary, danger; min height 36 px, 44 px under 600 px width; visible `:focus-visible` ring (`--focus`, 2 px, offset 2 px).
- Every field has a visible `<label>`; help text linked with `aria-describedby`.
- A status region (`role=status`, `aria-live=polite`) per page; a toast area for action results.
- `document.title` carries the project folder name and state, e.g. "● Running · claude-kanban — Kanban". Server sends `project` (folder name) in both API replies. Favicon: inline SVG data URI is blocked by `default-src 'self'`, so serve `web/favicon.svg` (**my call**).

## Board page
Layout, top to bottom:
1. **Header**: project name, status pill (icon + word), connection line ("Updated 12:04:31" / "Reconnecting…" / "Board server stopped — run `/kanban web` again"), and the valid actions only:
   - running: Pause (secondary), Pause now (danger)
   - pausing: Pause now (danger), Resume (primary; cancels the pause)
   - paused: Resume (primary)
   A sentence under the pill explains the state: "Running — working on <card>", "Pausing — stops after <card> ships or blocks", "Paused — nothing new starts until Resume".
2. **Now** panel (hero): the Doing card's title, chips (Phase, Size, asked N days ago with full date in `title`), plan progress bar with text "3 of 5 tasks", Step and Next action at body size. Empty: "Idle. Run `/kanban start` in Claude Code."
3. **Needs you** (Blocked), shown above Backlog with a count in its heading; each card shows its "Waits on …" reason and an "Unblock" (to backlog) action. Empty: "Nothing is waiting on you."
4. **Backlog**: list in board order; each card shows title, chips, a "Held" badge with the hold reason when `hold`, and actions "To top" (hidden on the first card) and "Block…". "Block…" opens an inline form asking "What does it wait for?" (required, one line); the reason is written on the card as `Waits on user: <reason>.` (**my call** on wording, matching SKILL.md's Blocked form). Empty: "Backlog is empty. Add a card with `/kanban backlog add <task>`."
5. **Recent releases**: a plain list of `shipped_versions`, collapsed under a `<details>` "Recent releases (N)" where N is the length of that list.
- A footer line: "Changes you make here reach Claude at its next step."
- Pause now asks inline before it fires: "Stop work now? Claude stops at its next step and saves the current card so Resume can pick it up." [Pause now] [Keep running].
- After an action: buttons in that row disabled while in flight; result in the toast ("Moved X to Blocked", or the error in danger style); `ok:false` is always shown as an error.

Behaviour:
- Polling: single-flight `setTimeout` loop, 2 s; a sequence number drops late replies; stops while `document.hidden`, resumes (with an immediate load) on `visibilitychange`; after 3 failed polls in a row show "Board server stopped" and disable actions; on success clear it.
- Change detection: skip the redraw when the payload string equals the last one; never redraw while an inline form (Block…, Pause now confirm) is open or focus is inside a card's actions; keep focus by restoring it to the same action on the same card title after a redraw.
- Token: read from `?token=`, kept in memory, removed from the address bar with `history.replaceState`.
- Card targeting: `/api/move` gets `{title, from, to}` (and `reason` for blocked); the server refuses with 409 "The board changed; try again" if the title is not in `from` (**my call**: fixes the wrong-card case without card ids).

## Setup page
Layout: a single column form in sections, each a `<fieldset>` with a `<legend>` and one help line:
1. **Framework** (radio cards with a one-line description each). Preselected: the project's saved framework; on a fresh project (no `.claude/kanban.json`, server sends `fresh: true`) Superpowers, marked "Recommended".
2. **Tools** (checkboxes with descriptions from `TOOLS`). graphify checked from config; ponytail unchecked unless config later records it (no record exists today: **my call**, leave as is).
3. **Tests and ship steps**: labelled inputs with help text; ship steps one per line (textarea). A third field "Commands to block while paused" (one regex per line) written to `release_commands`; the page suggests a regex for each ship-step line that looks like a command (first word, e.g. `npm publish` → `\bnpm\s+publish\b`), shown as a "Use suggestions" button, never auto-applied (**my call**).
4. **Models**: a summary line ("Defaults: orchestrator opus, implement sonnet, …") with "Change models" opening a `<details>` holding one row per role: role name in plain words + one-line help (from SKILL.md's role table), model select and mode select, each with an `aria-label`. Note on orchestrator: "applies from the next session". Warning when `final_review` is native (`aria-live`). "Reset models to defaults" resets only models (fixes B9 by naming it truthfully).
5. **Prompt optimizer**: checkbox with help.
6. **What happens after Save**: generated from the choices: the installs the agent will run in the terminal (framework, tools), the files it writes (`.claude/kanban.json`, `.claude/settings.json`, `.gitignore`), and the commit.
7. Actions: Save setup (primary, Enter submits), Cancel (secondary; confirms only if the form changed).

Behaviour:
- Load failure: hide the form, show the error and "Retry".
- Save: one-shot; button shows "Saving…" and both buttons disable; server-side errors re-enable and show the error next to the field when it names one, else in the status region.
- Success: the page shows a result panel "Saved. Claude continues in the terminal; you can close this tab." with the summary; title "Setup saved". Cancel: "Setup cancelled. Run `/kanban setup` again to restart."
- Lifetime: page sends `POST /api/ping` every 10 s; the server deadline becomes "no ping for 5 min" → exit 3 (5 min survives hidden-tab timer throttling, see Builder check) (**my call**: no `pagehide` beacon, because it fires on reload too and would cancel a reload). A request after the server is gone shows "Setup session ended. Run `/kanban setup` again." The `setup.md` step 0 text says a closed tab ends setup after about 5 minutes.

## Server changes (board.py)
- Static allow-list: `/`, `/app.css`, `/board.js`, `/setup.js`, `/favicon.svg`, served with correct `Content-Type`. Static files are served on the Host check alone, without the token (**my call**: they hold no data; the token guards `/api/*`). `/` without or with a wrong token serves the HTML page too; its JS shows "Open the link Claude printed (`/kanban web`)" when the API answers 403.
- Headers on every reply: `Content-Security-Policy: default-src 'self'; img-src 'self'; frame-ancestors 'none'; base-uri 'none'; form-action 'none'`, `X-Content-Type-Options: nosniff`, `Referrer-Policy: no-referrer`, existing `Cache-Control: no-store`.
- API accepts the token only in the `X-Token` header (drop `?token=` for `/api/*`: **my call**, the page always sends the header).
- `/api/board` and `/api/setup` add `project` (folder name); `/api/setup` adds `fresh` and `release_commands` support; `check_setup` validates `release_commands` (list of strings, each compiles with `re`).
- `/api/pause` and `/api/resume`: compute state before and after; add the event only when it changed; reply `{ok, state, message}` with a human message ("Paused. Work stops at once.", "Already paused.", "Can't resume: <gaps, one per line>"). The page renders line breaks.
- `/api/move`: `from` check (above); `reason` required when `to == "blocked"`, written into the card; the dirty-file error says "backlog.md has uncommitted changes (yours or Claude's); commit or wait, then retry".
- Send replies outside the global lock (build the body inside, write after).
- `serve` refuses to start when the pid file names a live process, printing that server's URL is not possible (token unknown), so it says "A board server is already running (pid N). `/kanban web stop` first." (**my call**).
- Events: `unread_events` and `add_event` take the same lock file (`fcntl.flock`) so a move between read and rewrite is not lost (**my call**: smallest fix; growth is bounded because read events are removed).
- Setup lifetime: `/api/ping` resets the idle deadline (above).

## Builder check: settled (all my calls)
1. Resume refused for gaps: the page never repairs. It shows "Can't resume from here: the board needs a repair. Ask Claude to run `/kanban resume`." (`ok:false`), no agent text. No repaired flag on the API.
2. Block… writes ` Waits on user: <reason>.` at the end of the card's first line, replacing any existing `Waits on …` clause there. Unblock moves the card to the bottom of Backlog (`to: "backlog"`) and strips the `Waits on …` clause from the first line. Prompt lines are never touched.
3. Token: kept in `sessionStorage` (key `kanban-token-<port>`) after it is stripped from the URL, so a reload in the same tab works; a new tab without the link gets the "Open the link Claude printed" page.
4. Release list count = `len(shipped_versions)`; the separate `shipped` count is not shown.
5. Setup idle cutoff 5 min without a ping (ping every 10 s while visible; browsers may throttle hidden tabs to ~1/min).
6. Pause now copy promises only what Claude does (see Board page).
7. The live-pid refusal applies to `serve` only, reusing the `serve stop` liveness test; `--setup` writes no pid file and is unaffected.

## Left to the builder
- Exact copy, icon shapes, spacing within the scale.
- How the focus-restore after redraw is keyed (title + action is the suggestion).
- Test structure inside `selftest`, one check per server change.

## Acceptance
- `python3 skills/kanban/board.py selftest` green, with new checks for: static allow-list + headers, no-token `/` returns HTML, API rejects `?token=`, pause/resume event only on change and `ok/state/message`, move `from` mismatch 409 and blocked `reason`, `check_setup` release_commands, setup ping deadline, pid refusal.
- Screenshots of both pages (light + dark, 1280 and 375 px) in a throwaway copy show the layout above, with no console errors; keyboard-only run through Pause now confirm, Block… form and Save works.
- CHANGELOG `[0.3.0]` section lists the changes; README and setup.md match the pages.
