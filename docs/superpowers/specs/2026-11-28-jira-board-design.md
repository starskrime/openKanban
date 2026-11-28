# Design: agent-driven Jira-style web board (v0.4.0)

Card: "Agent-driven Jira-style web board: card details, flow, drag and drop" (asked 2026-11-28). Research with file:line references: `docs/superpowers/specs/2026-11-28-jira-board-research.md`. Builds on the v0.3.0 pages (`skills/kanban/web/`). Autonomous card: every assumption is marked **my call**.

## Intent
The user wants the web board to work like a Jira board for agent-driven work: one page where people can see every card, click one and read its whole story without leaving the page, drag cards between columns, and search. The story is the point: the user's words and the prompt, what was built, the steps and why each was done, the AI's decisions and reasons, the release and what it fixed. That includes Shipped cards, which today are one line. It is "a tool for people to understand what's happening".

## Goals
1. Columns: Backlog, Doing, Blocked, Shipped on wide screens; stacked on narrow screens. Status sentence and pause actions stay on top (v0.3.0 header).
2. Click (or Enter on) any card, in any column, opens a details panel in the same page: right-side panel on wide screens, full-screen dialog under 600 px. URL hash `#card=<slug>` so a reload keeps it open; Esc closes and focus returns to the card.
3. The panel shows, per card: the user's words (verbatim quote), the Prompt, Size / Phase / Branch / Hold / Waits, links-as-text to Spec and Plan, the plan's task list, **Done** (each task with its commit and why), **Decisions** (each my call with why), Open findings, Tests, a **Timeline** (the board commits that moved the card through its phases, with times), and for Shipped cards the **Release** (version, date, the CHANGELOG section for that version, the commit range).
4. Shipped cards keep their story: at ship the scratchpad is archived to `docs/superpowers/cards/<slug>.md` (trimmed), and the Shipped section gets one structured line per card with a title and links. The one card shipped with a scratchpad before this (`browser-pages-ux`, v0.3.0) is backfilled from git once. Versions 0.1.0 and 0.2.0 show their CHANGELOG section and "No per-card story before 0.3.0."
5. Drag and drop between columns, with pointer events (mouse, touch, pen): Backlog → Blocked (opens the reason form), Blocked → Backlog, and reorder inside Backlog (drop before another card). Doing and Shipped are not drop targets and their cards are not draggable (**my call**: Doing is the agent's WIP-1 slot filled by `pick`; Shipped is history). A refused drop shows why in a toast.
6. Search: one search box (label "Search cards", `/` focuses it) filtering all columns by title, user quote, Prompt, phase and size, client-side; Shipped entries by title and clause.

## Non-goals (my calls)
- No editing in the panel (read-only first cut). No new card creation from the page (intake stays `/kanban backlog add`).
- No server-side full-text search over archives.
- No drop to or from Doing or Shipped; no "Do next" marker.
- No backfill for 0.1.0 / 0.2.0 (nothing to recover).

## Anti-goals
- A second page, a new site, or a pop-up window. Everything happens in `board.html`.
- Any external request, framework, build step, or `innerHTML` of card or story text.
- A second writer of the story: the agent's scratchpad stays the only place decisions are written (SKILL.md "Only you write it").
- Breaking the v0.3.0 keyboard path (To top / Block… / Unblock buttons stay and remain the WCAG 2.5.7 single-pointer alternative).

## Constraints
- Python stdlib server (`board.py`), plain JS/CSS in `skills/kanban/web/`, CSP `default-src 'self'` unchanged, token in `X-Token`, Host check, `textContent` only.
- `/api/card` is read-only, reads only paths derived from the card's own fields under `docs/superpowers/` (never a client path), response capped at 64 KB, and runs git with list args only.
- Poll of `/api/board` stays every 2 s and small; the panel's data comes from `/api/card` on open and when the open card's phase or Done count changes.
- `selftest` covers every server change; CHANGELOG [0.4.0]; release with `scripts/release.sh 0.4.0`.

## Approaches
1. **Archive at ship + structured Shipped line + `/api/card` (chosen, my call).** Small, plain files, fast, works offline; needs a SKILL.md/flow change for step 8 and a one-off backfill.
2. Read every story from git at request time. No flow change, but the server must find deleted slugs by history search, breaks on shallow clones, ~30 ms per click per git call, and cannot help old cards. Used only for the one-off backfill (`board.py archive <slug> <ship-commit>`).
3. A generated per-card file from a new `board.py ship` command. Cleaner long-term, larger change to the lifecycle; later.

## Data and format changes
- **Scratchpad template** (SKILL.md): Done lines become `- <task> — <commit> — why: <reason>`; Decisions lines `- my call: <decision> — why: <reason>` (most already read this way). A new heading `## Release` (version, date, commit range `<first>..<last>`), filled at ship.
- **Archive** (step 8 in SKILL.md, flows/superpowers.md, flows/plain.md and the other flows' ship step): `git mv docs/superpowers/scratchpads/<slug>.md docs/superpowers/cards/<slug>.md`, then drop the sections Worktree, Head, Step, In flight, Next action, Ledger. `board.py archive <slug>` does the move and trim (one command so agents do it the same way).
- **Shipped line**: one line per card under `## Shipped`, newest first: `- **<title>** — vX.Y.Z (YYYY-MM-DD): <clause>. Story: \`docs/superpowers/cards/<slug>.md\`.` The old prose paragraph stays as is and is still parsed for versions (`shipped_versions`).
- `gaps()` / `verify` must not ask for a scratchpad of a shipped card.

## Server (board.py)
- `pane_data`: each card adds `slug`, `quote` (user's words, capped 600 chars for search), `prompt` (capped 600); a `shipped` list of `{title, version, date, clause, slug}` from the new lines; old-prose versions stay in `shipped_versions`.
- `GET /api/card?slug=<slug>` → `{title, column, quote, prompt, fields{size,phase,branch,spec,plan,hold,waits}, plan_tasks[{n,title}], sections{done, decisions, open_findings, tests, notes, release}, timeline[{sha, date, subject}], changelog}`; sections come from the scratchpad (Doing/Backlog/Blocked) or the archive (Shipped); `timeline` from `git log --format=%h%x09%aI%x09%s -- backlog.md` filtered to subjects containing the title (cap 50); `changelog` = the CHANGELOG section of the card's version (Shipped only). 404 for an unknown slug. Slug = the scratchpad file's name when linked, else a lowercase-dash form of the title.
- `POST /api/move` gains `before: <title>` (only with `to: "backlog"`, from backlog or blocked): insert before that card; 409 "The board changed; try again." if it is not in Backlog.
- `board.py archive <slug>` (CLI, used at ship and for the backfill: `board.py archive browser-pages-ux --from <commit>` reads the deleted file from `<commit>^`).

## Page (board.html / board.js / app.css)
- Header unchanged (project, pill, sentence, actions, search box added at its right).
- Four columns (`<section>` each, `aria-labelledby`, count in heading); card tile = title, chips (phase, size), held/waits badge, actions row (keyboard path, unchanged). Doing column shows the Now content (progress, step, next action) in its tile.
- Drag: pointer events on a drag handle (`aria-label="Move <title>"`) and on the tile body for mouse; ghost tile, drop indicator line between Backlog cards, allowed columns highlighted, others dimmed with a not-allowed cursor; drop → same API calls as the buttons; on 409 the card goes back and the toast says why. Live region announces "Moved X to Blocked". Redraw paused while dragging or while the panel has focus-sensitive state. `prefers-reduced-motion` respected.
- Panel: `<aside>` (role=complementary, labelled) at ≥ 900 px beside the columns; `role=dialog` + `aria-modal` + focus trap under 600 px; between, an overlay panel. Sections in this order: header (title, column, chips, close), Your words, Prompt, Release (Shipped), Timeline, Plan tasks + Done, Decisions, Open findings, Tests, Notes, Spec/Plan paths. Story text rendered by a tiny renderer: paragraphs, `-` lists, `code` spans, headings, all via `textContent`.
- Search filters tiles live (debounced 100 ms), shows "N of M cards"; Esc clears.

## Builder check: settled (all my calls)
1. Archive header: `board.py archive` writes, right after the `# Scratchpad:` title, a section `## Card line` holding the card's exact backlog.md lines at ship (first line + its indented `Prompt:` line), plus `## Release`. `/api/card` parses `## Card line` with the same `Card` parser as the board, so Size, Phase, Branch, Spec, Plan (and from Plan, the task list) work for Shipped cards. A missing section → those fields are empty, not an error.
2. Shipped tiles: one tile per structured Shipped line (slug = its Story file name), plus one tile per old-prose version not covered by a structured line (slug `v0-2-0` style, from the version), served by `/api/card` from the CHANGELOG section only. The backfill (`board.py archive browser-pages-ux --from <ship-commit>`) also writes the structured Shipped line for that card and removes its `v0.3.0 (…)` clause from the old prose paragraph, so v0.3.0 shows once.
3. Slug: the linked scratchpad's file name when the card has one; else lowercase title with runs of non-alphanumerics as `-`; duplicate slugs get `-2`, `-3` in board order. A `#card=` that no longer resolves (renamed or moved card) closes the panel with a toast "That card is no longer on the board." `/api/card` maps slug → card on the server; no client path.
4. Timeline: union of (a) `git log -- backlog.md` commits whose subject contains the title and (b) `git log --follow` of the card's scratchpad/archive path; deduplicated, newest first, capped at 50. Partial history is acceptable for old cards.
5. This card ships with the new flow: at ship the lead runs the repo's own `python3 skills/kanban/board.py archive jira-board` (merged code), so v0.4.0 ships with a self-hosted example. The SKILL.md and flow edits are part of this card.
6. `before`: dropping a Backlog card on itself or on the card right after it is a no-op (200, no commit). On 409 (dirty backlog.md or board changed) the card snaps back and the toast says "Claude is writing to the board; try again in a moment." No automatic retry.
7. The board shows the 200 newest Shipped entries; /api/card resolves any shipped slug.

## Left to the builder
- Exact visuals within the v0.3.0 design system; drag ghost style.
- The renderer's exact Markdown subset beyond the list above.
- Test structure inside `selftest`.

## Acceptance
- selftest green with checks for: `pane_data` slug/quote/prompt/shipped list; `/api/card` for a Backlog, Doing (scratchpad) and Shipped (archive) card, 404, path never leaves `docs/superpowers/`, 64 KB cap; `/api/move` with `before`; `board.py archive` (move + trim, and `--from` backfill); `gaps()` ignores shipped cards.
- In a browser (light/dark, 1280 and 375): search filters; clicking any card (incl. the backfilled v0.3.0 card) opens the panel with its story; reload keeps it; drag Backlog → Blocked asks for the reason and moves it; drag to reorder Backlog; drag onto Doing is refused; the keyboard path still works; no console errors.
- CHANGELOG [0.4.0]; README and SKILL.md/flows describe the archive step.
