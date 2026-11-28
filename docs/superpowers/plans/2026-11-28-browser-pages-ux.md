# Browser pages UI/UX redesign Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Fix the bugs and redesign the two browser pages (live board, setup) of the kanban plugin as one accessible, coherent design, with the server changes they need.

**Architecture:** The stdlib server in `skills/kanban/board.py` (`make_server` ~L847) serves an allow-list of static files from `skills/kanban/web/` (no inline script/style, strict CSP) plus the token-guarded JSON API. Pages: `board.html`+`board.js`, `setup.html`+`setup.js`, shared `app.css`, `favicon.svg`.

**Tech Stack:** Python 3 stdlib (http.server, json, re, fcntl), plain HTML/CSS/JS (no build, no dependencies, no external requests).

**Spec:** `docs/superpowers/specs/2026-11-28-browser-pages-ux-design.md` (review with line refs: `docs/superpowers/specs/2026-11-28-browser-pages-ux-review.md`). Executors read both.

## Global Constraints
- No dependency, no build step, no CDN, web font or any external request.
- Security model kept: 127.0.0.1 bind, Host allow-list, constant-time token compare, card text only via `textContent`.
- CSP on every reply: `default-src 'self'; img-src 'self'; frame-ancestors 'none'; base-uri 'none'; form-action 'none'`; plus `X-Content-Type-Options: nosniff`, `Referrer-Policy: no-referrer`, `Cache-Control: no-store`.
- `/api/*` accepts the token only in header `X-Token`.
- Text and background pairs ≥ 4.5:1 (large text ≥ 3:1) in light and dark.
- No agent-facing text on a page (e.g. nothing that says "follow … in SKILL.md").
- Tests live in `board.py selftest`; run `python3 skills/kanban/board.py selftest` (prints `selftest ok` or raises). Every server change gets a check there.
- Navigation: `graphify explain "<Symbol>"`, then `sed -n a,bp`; never read all of board.py.
- Commits: `v0.3.0: <what>`.

## Review Focus
1. Card titles with quotes, `<`, `&`, `**` or em dashes: moving, blocking and unblocking must target exactly that card and render it as text. (Task 3 test uses a title `A "<b>" & co`.)
2. Two board servers for one repo: `serve` while one is live must refuse, not orphan the first. (Task 2 test.)
3. Page reloaded or the server restarted: a reload in the same tab still works (sessionStorage token); a stale token shows the "open the link" state, not a raw JSON page. (Task 1 test for `/` without token returning HTML; Task 6 manual check.)
4. backlog.md dirty when a move is requested: 409 with the new message, file untouched. (Task 3 test.)
5. Setup tab closed: the server exits 3 after 5 min without ping, not 30 min. (Task 4 test with an injectable idle limit.)

---

### Task 1: Static files, headers, token, project name

**Files:**
- Modify: `skills/kanban/board.py` (`make_server` ~L847-933: `send`, the token check ~L875, `route` ~L891-925)
- Create: `skills/kanban/web/app.css`, `skills/kanban/web/board.js`, `skills/kanban/web/setup.js`, `skills/kanban/web/favicon.svg` (placeholder content now; Tasks 5-7 fill them)
- Test: `selftest` web block (~L1371)

**Interfaces:**
- Produces: `STATIC = {"/app.css": ("app.css","text/css"), "/board.js": (...,"text/javascript"), "/setup.js": (...), "/favicon.svg": (...,"image/svg+xml")}` at module level; `GET /` serves `board.html` or `setup.html` (by `setup` flag) with or without a token; static paths need only the Host check; `/api/*` needs `X-Token`. `/api/board` and `/api/setup` replies gain `"project": os.path.basename(root)`.
- `shipped_versions(text) -> list[str]` (module level): finds `v?(\d+\.\d+\.\d+) \(([^()]*)\)` in the Shipped section, newest first by numeric version, capped at 8; used by both `pane_data` and `status` (status regex ~L313-316 currently misses a `v` prefix; pane_data ~L450-456 lists oldest first). `pane_data` drops the `shipped` count.
- Selftest helper `raw(srv, path, headers)` → `(status, headers, bytes)` for non-JSON replies.

- [ ] **Step 1: Failing tests** in the web block: `raw(srv,"/",{})` → 200, `text/html`, header `Content-Security-Policy` equals the constant above; `raw(srv,"/app.css",{})` → 200 `text/css`; `raw(srv,"/nope.js",{})` → 404; `call(srv,tok,"/api/board?token="+tok, header=False)` → 403; `call(srv,tok,"/api/board")[1]["project"] == os.path.basename(web)`; every reply has `X-Content-Type-Options: nosniff`; `shipped_versions("## Shipped\n\nv0.2.0 (b): x. v0.1.0 (a): y. 0.10.0 (c)")` → `["0.10.0 (c)"…]` order `0.10.0, 0.2.0, 0.1.0`, and `status` output of that board lists `0.2.0`.
- [ ] **Step 2: Run** `python3 skills/kanban/board.py selftest` → fails on the first new assert.
- [ ] **Step 3: Implement**: `send` adds the security headers; route order: Host check → STATIC/`/` → token (header only) → API.
- [ ] **Step 4: Run** selftest → `selftest ok`.
- [ ] **Step 5: Commit** `v0.3.0: server serves static page files with CSP; API token header only`.

### Task 2: Pause/resume replies, send outside the lock, one server per repo

**Files:**
- Modify: `skills/kanban/board.py` (`route` pause/resume ~L920-925, the lock use ~L893, `serve` ~L939-984)
- Test: `selftest`

**Interfaces:**
- Produces: `POST /api/pause {now: bool}` and `POST /api/resume` reply `{"ok": bool, "state": "running"|"pausing"|"paused", "message": str}`. Messages (exact): pause → `"Pausing. Claude finishes the current card, then stops."`; pause now → `"Paused. Claude stops at its next step."`; already in that state → `"Already paused."` / `"Already pausing."` / `"Already running."`; resume ok → `"Running."`; resume refused (gaps) → ok false, `"Can't resume from here: the board needs a repair. Ask Claude to run /kanban resume."`. `add_event` only when state before ≠ after.
- `serve` (not `--setup`): if `pid_file(root)` names a live board.py process (same liveness test as `serve stop`), print `A board server is already running (pid N). Run /kanban web stop first.` to stderr, exit 1.

- [ ] **Step 1: Failing tests**: pause twice → second reply `ok true, message "Already pausing."`, and `unread_events(web)` has one pause event; resume refused on a board with a gap → `ok false` and no event; with a live pid file (write `os.getpid()` of a running child `python3 board.py serve`-like stub or the test's own server process as the liveness test allows) `serve` returns 1.
- [ ] **Step 2: Run** selftest → fails.
- [ ] **Step 3: Implement**; build the reply under the lock, write it after releasing it.
- [ ] **Step 4: Run** selftest → `selftest ok`.
- [ ] **Step 5: Commit** `v0.3.0: pause/resume replies carry ok, state, message; one board server per repo`.

### Task 3: Moves target the right card; Blocked reason; events lock

**Files:**
- Modify: `skills/kanban/board.py` (`move_card` L753-799, `add_event` L732, `unread_events` L738, `/api/move` route)
- Note: an add_event between the read and the delete must not be lost (test: claim, then add, then read again → the new event is returned).
- Test: `selftest`

**Interfaces:**
- Produces: `move_card(root, title, to, frm=None, reason=None)`; `POST /api/move {title, from: "backlog"|"blocked", to: "backlog"|"backlog-top"|"blocked", reason?}`. Errors (409, exact): title not in `from` → `"The board changed; try again."`; dirty file → `"backlog.md has uncommitted changes (yours or Claude's). Commit or wait, then try again."`; `to=="blocked"` without non-empty `reason` → 400 `"Say what the card waits for."`. Into Blocked: first line's existing `Waits on …` clause (regex `\s*Waits on [^.]*\.` ) replaced by ` Waits on user: <reason>.` at the line end. Blocked → backlog: that clause stripped, card appended at the bottom. Second (Prompt) line never edited. `reason` has `"` and newlines removed, max 200 chars.
- `unread_events` claims the file first: `os.replace(path, path + ".reading")`, reads it, deletes it (read rows are not kept, so the file no longer grows; an append during the read goes to a fresh file). `add_event` unchanged (append).

- [ ] **Step 1: Failing tests**: add a backlog card titled `A "<b>" & co`; block it with reason `needs a key` → its line ends `Waits on user: needs a key.`, `pane_data` shows it in blocked with that wait; unblock → last backlog card, no `Waits on`; move with wrong `from` → 409 exact message; block without reason → 400; dirty backlog.md → 409 exact message and file unchanged.
- [ ] **Step 2: Run** selftest → fails.
- [ ] **Step 3: Implement.**
- [ ] **Step 4: Run** selftest → `selftest ok`.
- [ ] **Step 5: Commit** `v0.3.0: web moves check the source column and record why a card is blocked`.

### Task 4: Setup API: fresh, release_commands, ping lifetime

**Files:**
- Modify: `skills/kanban/board.py` (`/api/setup` ~L903, `check_setup` L802-827, `write_config` L830, setup deadline in `serve` ~L972-975), `skills/kanban/setup.md` step 0
- Test: `selftest`

**Interfaces:**
- Produces: `/api/setup` adds `"fresh": not os.path.exists(<root>/.claude/kanban.json)`; `check_setup` accepts `release_commands: list[str]` (each `re.compile`s; else 400 `"Not a valid pattern: <p>"`) and writes it; `POST /api/ping` → `{"ok": true}` and resets `server.last_ping`; the setup server exits 3 when `time.monotonic() - last_ping > SETUP_IDLE` with `SETUP_IDLE = 300` (module constant, the test sets a small value). setup.md step 0: "Closing the page ends setup after about 5 minutes (exit 3)".

- [ ] **Step 1: Failing tests**: fresh repo → `fresh true`; save with `release_commands: ["\\bnpm\\s+publish\\b"]` → in kanban.json; `["("]` → 400; with `SETUP_IDLE = 0.5` and no ping the server's exit_code becomes 3 within 2 s; with pings it stays up.
- [ ] **Step 2: Run** selftest → fails.
- [ ] **Step 3: Implement.**
- [ ] **Step 4: Run** selftest → `selftest ok`.
- [ ] **Step 5: Commit** `v0.3.0: setup API: fresh flag, release_commands, idle timeout by ping`.

### Task 5: Design system `app.css` and favicon

**Files:**
- Modify: `skills/kanban/web/app.css`, `skills/kanban/web/favicon.svg`

**Interfaces:**
- Produces (class names the pages use): `.page`, `.header`, `.pill` + `.pill--running|--pausing|--paused|--offline`, `.btn` + `.btn--primary|--secondary|--danger`, `.panel`, `.now`, `.chip`, `.badge`, `.progress` (on a `<progress>`), `.card`, `.card__actions`, `.inline-form`, `.empty`, `.toast` + `.toast--error`, `.status`, `.field`, `.help`, `.choice` (radio/checkbox card), `.sr-only`. Tokens from the spec: `--surface --surface-2 --ink --muted --line --accent --on-accent --ok --warn --danger --focus`, light + `prefers-color-scheme: dark`; spacing 4/8/12/16/24/32, sizes 13/15/18/24, radius 8; buttons min-height 36 px, 44 px under 600 px; `:focus-visible` 2 px `--focus` ring, offset 2 px; `prefers-reduced-motion` respected.

- [ ] **Step 1: Write** the tokens and components.
- [ ] **Step 2: Check contrast**: a throwaway Python snippet computes WCAG ratios for every ink/surface, muted/surface, on-accent/accent, danger/surface, warn/surface, ok/surface pair in both themes; all ≥ 4.5. Put the ratios in the commit message body.
- [ ] **Step 3: Commit** `v0.3.0: shared design tokens and components`.

### Task 6: Board page

**Files:**
- Modify: `skills/kanban/web/board.html`, `skills/kanban/web/board.js`

**Interfaces:**
- Consumes: `/api/board` (Task 1 `project`), `/api/pause|resume` (Task 2), `/api/move` (Task 3), classes (Task 5).
- Layout, copy and behaviour exactly as the spec's "Board page" and "Builder check: settled" items 1-4, 6: header with state pill + sentence + connection line + state-valid actions; Pause now inline confirm; Now panel; Needs you (Blocked) with Unblock; Backlog with To top / Block… inline form (required reason); Recent releases `<details>`; footer line; empty and loading states; `document.title` "● <State> · <project> — Kanban".
- JS: token from `?token=` → `sessionStorage["kanban-token-"+location.port]` → `history.replaceState` to `/`; single-flight 2 s loop with sequence numbers; stop when hidden; 3 failures → offline state, actions disabled; redraw skipped when the payload string is unchanged or an inline form is open; focus restored to the same card title + action after redraw; 403 → "Open the link Claude printed when it ran /kanban web." state.

- [ ] **Step 1: Write** board.html (no inline script/style; `<script src="/board.js" defer>`, `<link rel="stylesheet" href="/app.css">`, `<link rel="icon" href="/favicon.svg">`) and board.js.
- [ ] **Step 2: Verify in a browser** on a throwaway copy of the repo (`cp -r` to the scratchpad, `KANBAN_NO_BROWSER=1 python3 skills/kanban/board.py serve`): screenshots light and dark at 1280 and 375 px; no console errors; keyboard-only: Tab to Block…, type reason, Enter → card in Needs you; Pause now → confirm → state paused; reload → still works.
- [ ] **Step 3: Run** selftest → `selftest ok`.
- [ ] **Step 4: Commit** `v0.3.0: board page redesign`.

### Task 7: Setup page

**Files:**
- Modify: `skills/kanban/web/setup.html`, `skills/kanban/web/setup.js`

**Interfaces:**
- Consumes: `/api/setup` (`fresh`, `project`, Task 4), `/api/save` with `release_commands`, `/api/ping`, `/api/cancel`, classes (Task 5).
- Layout, copy and behaviour exactly as the spec's "Setup page": sections Framework (Superpowers preselected when `fresh`), Tools, Tests and ship steps (+ "Commands to block while paused" with "Use suggestions": for each ship-step line, pattern `\b` + words joined by `\s+` + `\b` from its first two words), Models (summary + `<details>`, plain role names + help from SKILL.md's role table, native final_review warning `aria-live`, "Reset models to defaults"), Prompt optimizer, What happens after Save (generated), actions (Enter submits; Cancel confirms only when dirty). Load failure → Retry; one-shot Save with "Saving…"; result panels for saved/cancelled; ping every 10 s while visible; network failure after end → "Setup session ended. Run /kanban setup again."

- [ ] **Step 1: Write** setup.html and setup.js.
- [ ] **Step 2: Verify in a browser** on a throwaway copy (`serve --setup`): screenshots light/dark, 1280/375; no console errors; keyboard-only fill and Save; double-click Save sends one request; the server prints one JSON line with `release_commands`.
- [ ] **Step 3: Run** selftest → `selftest ok`.
- [ ] **Step 4: Commit** `v0.3.0: setup page redesign`.

### Task 8: Docs and release notes

**Files:**
- Modify: `README.md` (the `/kanban web` and setup page descriptions), `CHANGELOG.md` (new `## [0.3.0] - <date>` above 0.2.0: Added / Changed / Fixed from Tasks 1-7), `skills/kanban/SKILL.md` `web` row only if its wording no longer matches.

- [ ] **Step 1: Write** the docs; check each claim against the pages.
- [ ] **Step 2: Run** selftest → `selftest ok`.
- [ ] **Step 3: Commit** `v0.3.0: docs and changelog`.
