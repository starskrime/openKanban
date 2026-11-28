# Agent-driven Jira-style web board Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** One-page Jira-style board: columns, a details panel with each card's full story (Shipped included), drag and drop, search; card stories kept at ship.

**Architecture:** Server (`skills/kanban/board.py`): richer `pane_data`, structured Shipped lines, `GET /api/card`, `before` on `/api/move`, `board.py archive`. Lifecycle (SKILL.md, flows): scratchpad Done/Decisions carry `why:`, ship archives the scratchpad to `docs/superpowers/cards/<slug>.md`. Page (`skills/kanban/web/`): columns + search, panel, pointer-event DnD.

**Tech Stack:** Python 3 stdlib; plain HTML/CSS/JS; git CLI (list args).

**Spec:** `docs/superpowers/specs/2026-11-28-jira-board-design.md` (incl. "Builder check: settled"); research `docs/superpowers/specs/2026-11-28-jira-board-research.md`.

## Global Constraints
- No dependency, no build, no external request; CSP `default-src 'self'` unchanged; `X-Token` header; Host check; card/story text only via `textContent` (never `innerHTML`).
- `/api/card` is read-only; reads only `docs/superpowers/**` paths derived from the card's own fields or its slug's archive; response ≤ 64 KB (truncate sections, set `"truncated": true`).
- Git calls use list args; timeline capped at 50.
- Keyboard path of v0.3.0 (To top / Block… / Unblock) stays.
- Tests in `board.py selftest` (`python3 skills/kanban/board.py selftest` → `board.py: selftest passed`).
- Subagent safety: NEVER `pkill`/`killall`; never `board.py serve`/`serve stop` from a worktree or the main checkout; browser checks only on a throwaway copy with its own `git init`, killed by pid. No `timeout` binary.
- Commits `v0.4.0: <what>`.

## Review Focus
1. Shipped card with no archive and an old-prose version (0.2.0): panel shows the CHANGELOG section and "No per-card story before 0.3.0." (Task 3 test.)
2. A slug that tries to escape (`../x`, absolute path, `%2e%2e`): 404, no file read outside `docs/superpowers/`. (Task 3 test.)
3. Two cards with the same title: distinct slugs `x`, `x-2`; each opens its own story. (Task 1 test.)
4. Drag while Claude has backlog.md dirty: 409, card snaps back, toast. (Task 4 test for the server; Task 8 browser check.)
5. Archive run twice or on a missing scratchpad: clear error, nothing half-moved. (Task 2 test.)

---

### Task 1: Board data: slugs, quote, prompt, shipped tiles
**Files:** Modify `skills/kanban/board.py` (`Card` ~L120-145, `brief`/`pane_data` ~L438-470, `shipped_versions`); Test: `selftest`.
**Interfaces — Produces:** `card_slug(card, taken: set) -> str` (scratchpad file stem if linked, else `re.sub(r"[^a-z0-9]+","-",title.lower()).strip("-")`, `-2`… on clash); `shipped_entries(text) -> list[dict]` parsing lines `- **<title>** — vX.Y.Z (YYYY-MM-DD): <clause>. Story: \`docs/superpowers/cards/<slug>.md\`.` into `{title, version, date, clause, slug}`; `pane_data` cards gain `slug`, `quote` (≤600), `prompt` (≤600); new `shipped: [...]` = structured entries + one `{title: "v0.2.0", version, date, clause, slug: "v0-2-0", legacy: true}` per old-prose version not covered.
- [ ] Step 1 tests: two cards titled `Dup` → slugs `dup`, `dup-2`; a card with `Scratchpad: \`docs/superpowers/scratchpads/abc.md\`` → `abc`; quote/prompt present and capped; a Shipped section with one structured line (v0.3.0) plus prose `v0.2.0 (…): x. v0.1.0 (…): y.` → `shipped` has 3 entries, newest first, the two legacy ones flagged.
- [ ] Step 2 run → fail. Step 3 implement. Step 4 run → pass. Step 5 commit `v0.4.0: board data carries slugs, quotes, prompts and shipped cards`.

### Task 2: `board.py archive` and gaps
**Files:** Modify `board.py` (new `archive(root, slug, frm=None)`, `main` dispatch, `gaps()` ~L256, docstring); Test: `selftest`.
**Interfaces — Produces:** CLI `board.py archive <slug> [--from <commit>]` → exit 0, prints `Archived: docs/superpowers/cards/<slug>.md`. Steps: read `docs/superpowers/scratchpads/<slug>.md` (or with `--from`, `git show <commit>^:docs/superpowers/scratchpads/<slug>.md` and the card lines from `git show <commit>^:backlog.md`); write `docs/superpowers/cards/<slug>.md` = title + `## Card line` (exact card lines) + kept sections (Card, Prompt, Decisions, Done, Open findings, Tests, External state, Notes, Release) — dropped: Branch, Worktree, Head, Step, In flight, Next action, Ledger; remove the scratchpad (`git rm` when tracked); with `--from`, also add the structured Shipped line and remove that version's clause from the prose paragraph. Errors (exit 1, nothing changed): unknown slug, archive already exists. `gaps()` ignores cards not in Doing.
- [ ] Step 1 tests: archive a Doing card's scratchpad → file with `## Card line` and without `## Head`; scratchpad gone; second run → exit 1, files unchanged; `--from` on a commit that deleted a scratchpad → archive + structured Shipped line, prose clause removed; `gaps()` with a shipped card and no scratchpad → none.
- [ ] Steps 2-5 as Task 1. Commit `v0.4.0: board.py archive keeps a card's story at ship`.

### Task 3: `GET /api/card`
**Files:** Modify `board.py` (`route`, new `card_story(root, slug) -> dict`); Test: `selftest`.
**Interfaces — Consumes:** Task 1 slugs and `shipped_entries`, Task 2 archive format. **Produces:** reply `{title, column, quote, prompt, fields{size,phase,branch,spec,plan,hold,waits}, plan_tasks[{n,title}], sections{done,decisions,open_findings,tests,notes,release}, timeline[{sha,date,subject}], changelog, legacy: bool, truncated: bool}` (Spec "Server", "Builder check" 1-4). Section texts are raw markdown strings. Legacy versions: `changelog` + `sections` empty + `legacy: true`.
- [ ] Step 1 tests: Backlog card (no scratchpad) → quote/prompt/fields, empty sections; Doing card with scratchpad → done/decisions text; archived Shipped card → fields from `## Card line`, plan_tasks from its plan file, changelog section of its version; legacy `v0-2-0` → changelog only; `../etc`, `%2e%2e%2fx`, `/abs` and unknown → 404; a 100 KB archive → reply ≤ 64 KB with `truncated: true`; timeline includes a `backlog.md: <title> …` commit and a commit touching the scratchpad.
- [ ] Steps 2-5. Commit `v0.4.0: /api/card returns a card's full story`.

### Task 4: `/api/move` `before`
**Files:** Modify `board.py` (`move_card`, route); Test: `selftest`.
**Interfaces — Produces:** `move_card(root, title, to, frm=None, reason=None, before=None)`; `before` only with `to == "backlog"`: insert the card's block before that Backlog card; `before` not in Backlog → 409 "The board changed; try again."; moving onto itself or the card right after it → 200, no commit; dirty file → existing 409 message.
- [ ] Step 1 tests: Backlog `[A,B,C]`, move C before A → `[C,A,B]`; Blocked D before B → `[A,D,B,C]` with its Waits clause stripped; A before B (already there) → no new commit; `before: "Zed"` → 409; dirty → 409.
- [ ] Steps 2-5. Commit `v0.4.0: web moves can reorder the backlog`.

### Task 5: Lifecycle docs (SKILL.md, flows, README)
**Files:** Modify `skills/kanban/SKILL.md` (scratchpad template: Done `— why:`, Decisions `— why:`, new `## Release`; step 8 Ship: run `board.py archive <slug>`, add the structured Shipped line format), `skills/kanban/flows/{superpowers,plain,speckit,bmad}.md` (their ship step: same), `README.md` (web board description).
- [ ] Step 1 write; Step 2 check every ship step now archives and none still says "delete its scratchpad"; Step 3 selftest; Step 4 commit `v0.4.0: ship archives the card's story`.

### Task 6: Page: columns and search
**Files:** Modify `skills/kanban/web/board.html`, `board.js`, `app.css`.
**Interfaces — Consumes:** `/api/board` from Task 1. **Produces:** DOM: `section.col[data-col="backlog|doing|blocked|shipped"]` each with `h2` (count) and `ol.col__list`; tile `li.tile[data-slug]` containing a title `button.tile__open` (opens the panel in Task 7), chips, badges, actions row (existing buttons). Search `input#search[type=search]` with label "Search cards", `/` focuses, Esc clears, 100 ms debounce, status "N of M cards"; filters by title, quote, prompt, phase, size (Shipped: title, clause).
- [ ] Step 1 build; Step 2 browser check on a throwaway copy (1280 four columns, 375 stacked, light/dark, search filters, keyboard path still works, no console errors), screenshots `jira-cols-*.png`; Step 3 selftest; Step 4 commit `v0.4.0: board columns and search`.

### Task 7: Page: details panel
**Files:** Modify `board.html`, `board.js`, `app.css`.
**Interfaces — Consumes:** `GET /api/card?slug=` (Task 3), tiles from Task 6. Panel per Spec "Page": `<aside id="panel">` beside the columns ≥ 900 px, overlay 600-899, full-screen `role=dialog aria-modal` + focus trap < 600; hash `#card=<slug>`; Esc/close returns focus to the tile; sections in the spec's order; tiny renderer (paragraphs, `-` lists, `code`, headings) via `textContent`; refetch when the open card's phase or Done count changes; unknown slug → close + toast "That card is no longer on the board."; legacy → CHANGELOG + "No per-card story before 0.3.0."
- [ ] Step 1 build; Step 2 browser check (open Backlog, Doing, Shipped (archived) and a legacy tile; reload keeps it; Esc returns focus; mobile dialog traps focus), screenshots `jira-panel-*.png`; Step 3 selftest; Step 4 commit `v0.4.0: card details panel`.

### Task 8: Page: drag and drop
**Files:** Modify `board.js`, `app.css` (`board.html` only for a live region if needed).
**Interfaces — Consumes:** `/api/move` incl. `before` (Task 4), tiles (Task 6), the Block… reason form (v0.3.0). Pointer events (mouse, touch, pen) on a drag handle `button.tile__drag[aria-label="Move <title>"]` and the tile body (mouse); ghost tile; drop indicator between Backlog tiles; allowed columns highlighted, Doing/Shipped dimmed with not-allowed cursor; Backlog→Blocked opens the reason form inline on drop; on 4xx the tile snaps back and the toast shows the server message (409 → "Claude is writing to the board; try again in a moment."); live region "Moved X to Blocked"; polling redraw paused while dragging; reduced motion respected.
- [ ] Step 1 build; Step 2 browser check (drag Backlog→Blocked with reason, Blocked→Backlog, reorder in Backlog, drop on Doing refused, touch emulation drag, keyboard path still works), screenshots `jira-dnd-*.png`; Step 3 selftest; Step 4 commit `v0.4.0: drag and drop`.

### Task 9: Release notes and backfill rehearsal
**Files:** Modify `CHANGELOG.md` ([0.4.0]). No backlog.md change on the branch: backlog.md lives on main and changes there constantly, so the real backfill (`board.py archive browser-pages-ux --from d3f47f1`) and this card's own archive run on main at ship (my call, avoids merge conflicts).
- [ ] Step 1 rehearse on a throwaway clone of the branch (own git init not needed: a `git clone` of the repo at main + checkout of the branch): run `python3 skills/kanban/board.py archive browser-pages-ux --from d3f47f1`; check the archive file, the structured Shipped line, the prose clause removed, and that `/api/card?slug=browser-pages-ux` would read it (call `card_story` in python). Delete the clone.
- [ ] Step 2 CHANGELOG [0.4.0] (Added/Changed/Fixed). Step 3 selftest. Step 4 commit `v0.4.0: changelog`.
