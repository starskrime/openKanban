# Scratchpad: Agent-driven Jira-style web board: card details, flow, drag and drop

## Card line

- ~~**Agent-driven Jira-style web board: card details, flow, drag and drop**~~ (asked 2026-11-28) — user: "I don't know you did or no, but also I realized actually in a browser that Kanban board actually not very interactive, you know, and not all information is here. Like I want to see like a Jira board, you know, like I click on it, I want to see what was a prompt inside of, you know, inside of the ticket, and what tasks happened, what AI decision did make, you know, that I can see the flow. And also I want to like a drag and drop between boards, not just a move. And also I want to see like a really inside of this tickets. Like I see, for example, ship it 1 line, but I don't see what was developed, why it's developed, what it fixed, you know. So just imagine this Kanban board actually it's a new way agent driven Jira board, which is user can click, but I don't want it to open multiple sites. Like everything should be like it's one page, and you're clicking on it, it opens like a small window on this in same view, and you're searching, you're clicking, you view, you're doing, you see everything. So what was the prompt, what he built, what's the release, what AI make a decision, what was the steps, why each step did it, you know, reason. So it will be like a nice, you know, that how to say, tool for the people to understand what's happening.". Size: project. Phase: review. Branch: feat/jira-board. Spec: `docs/superpowers/specs/2026-11-28-jira-board-design.md`. Plan: `docs/superpowers/plans/2026-11-28-jira-board.md`. Scratchpad: `docs/superpowers/scratchpads/jira-board.md`.
  Prompt: Turn the kanban web board (the page board.py serve shows) into an agent-driven Jira-style board that is fully interactive and lives on one page, so people can see what is happening. Clicking a card opens a small panel or modal in the same view, never a new page or site, and shows everything about that card: the prompt, what was built, the tasks or steps with the reason each was done, the AI decisions with their reasons, the release, and what it fixed and why, including for Shipped cards that now show only a one-line entry. Add drag and drop of cards between columns, not just a move control, plus search. Add nothing else. Acceptance: in the browser I can search, click any card, read its full story in the panel without leaving the page, and drag a card to another column.

## Card

user: "I don't know you did or no, but also I realized actually in a browser that Kanban board actually not very interactive, you know, and not all information is here. Like I want to see like a Jira board, you know, like I click on it, I want to see what was a prompt inside of, you know, inside of the ticket, and what tasks happened, what AI decision did make, you know, that I can see the flow. And also I want to like a drag and drop between boards, not just a move. And also I want to see like a really inside of this tickets. Like I see, for example, ship it 1 line, but I don't see what was developed, why it's developed, what it fixed, you know. So just imagine this Kanban board actually it's a new way agent driven Jira board, which is user can click, but I don't want it to open multiple sites. Like everything should be like it's one page, and you're clicking on it, it opens like a small window on this in same view, and you're searching, you're clicking, you view, you're doing, you see everything. So what was the prompt, what he built, what's the release, what AI make a decision, what was the steps, why each step did it, you know, reason. So it will be like a nice, you know, that how to say, tool for the people to understand what's happening."
Asked 2026-11-28. Size: project. Spec: docs/superpowers/specs/2026-11-28-jira-board-design.md (research: ...-jira-board-research.md). Plan: docs/superpowers/plans/2026-11-28-jira-board.md (9 tasks).

## Prompt

Turn the kanban web board (the page board.py serve shows) into an agent-driven Jira-style board that is fully interactive and lives on one page, so people can see what is happening. Clicking a card opens a small panel or modal in the same view, never a new page or site, and shows everything about that card: the prompt, what was built, the tasks or steps with the reason each was done, the AI decisions with their reasons, the release, and what it fixed and why, including for Shipped cards that now show only a one-line entry. Add drag and drop of cards between columns, not just a move control, plus search. Add nothing else. Acceptance: in the browser I can search, click any card, read its full story in the panel without leaving the page, and drag a card to another column.

## Done

- research written (story sources, what ship loses, options A-D, DnD limits, 10 open questions)
- T1 dd8d217: card_slug, shipped_entries, shipped_all; pane_data slug/quote/prompt/shipped (cap 40); slug order Doing, Blocked, Backlog. selftest passed.
- T1 review: approve + 2 fixes (legacy clause cut at first dot; date only if ISO) -> done in a175ad7.
- T2 a175ad7: archive(root, slug, frm) + CLI `archive <slug> [--from]`, Board.parse() split out; gaps() already Doing-only. selftest passed.
- T2 review: pass + 3 minors (half-state, clause pick at commit, --from validation) -> fixed in 428256c.
- T3 428256c: card_story + GET /api/card (slug resolution, realpath containment, plan_tasks, sections, timeline union incl. --grep, changelog, 64 KB cap). my call: accept timeline --grep query and archive W_OK precheck. selftest passed.
- T4 fbba547: move_card before=, no-op detection, 400/409 messages. NOTE: implementer bumped .claude-plugin/plugin.json to 0.4.0 unasked -> MUST revert to 0.3.0 (release.sh needs a higher version). selftest passed.
- T4 review: pass (minor: blank line inside a card leaves indented lines behind = audit card 'Web move keeps a card's sub-cards', left to that card).
- T3 fix round cef6312: cap loop terminates (bytes; shrink texts then drop plan_tasks/timeline), git timeout=5, -n 200, timeline sorted by datetime, shipped slug lookup uncapped, archive leaks closed, --from unreadable -> BoardError, plugin.json back to 0.3.0. selftest passed.
- T5 7002961 docs (SKILL template why:/Release, ship archives, flows, README); review pass + fix 9f951bd (archive before the card leaves Doing). selftest passed.
- T6 db82543: four columns (2x2 at 800, stacked at 375), Shipped column replaces Recent releases, search with / and Esc, card:open event. Browser-checked; screenshots scratchpad/jira-cols-*.png. Lead saw: Doing tile lacks Now content; legacy tiles show version twice. selftest fails in a throwaway COPY (passes in worktree) — reviewer to explain.
- T6 review: approve + 2 fixes (legacy chip, data-key focus) -> 6a050d3. Doing Now content was fine (fixture lacked data). Copy-only selftest failure not reproducible.
- T7 77cdb4a: details panel (aside >=900, overlay 600-899, dialog <600 with focus trap), #card= hash, renderer via textContent, refetch on phase/Done change. Browser 21/22 (only failure = expected 404 log). Screenshots scratchpad/jira-panel-*.png.
- T7 review: pass, 6 minors (inert background at <600, Back focus, history entries, refetch retry, renderer line breaks + ordered lists, scrollers tabindex) -> folded into T8 implementer.
- T7 fixes 50360e3; T8 0be5f97 pointer-event DnD (handle on touch, tile body with mouse), Backlog<->Blocked, reorder, Doing/Shipped refused, 409 snap back. Browser 35/36 (only failure = expected 409 network log). Screenshots scratchpad/jira-dnd-*.png.
- T8 review: approve + fixes (drop after redraw, stale press, lost capture/outside release, 409 helper, panel history, list siblings, pre tabindex, drag handle aria-hidden) -> f88948a, browser-rechecked. my call: keep <br> joins in paragraphs (scratchpads are line-based).
- T9 1fa16d2 CHANGELOG [0.4.0]; backfill rehearsal on a clone passed (archive file, structured Shipped line, prose v0.3.0 removed, card_story returns shipped story).
- Drift check: no blocking drift. Prompt corrected (dropped stale 'building on the UI/UX redesign card already in progress'). To do in fix wave: Doing/Shipped refusal toast explains who runs them ('Doing is Claude's slot: it picks the next card.' / 'Shipped is set when Claude ships a card.'); CHANGELOG/README say drag works between Backlog and Blocked.
- Final review (opus): fix needed. MUST board.py:108-114 git() 5 s timeout also hits board commits (slow pre-commit hook -> index.lock left, all later commits fail); also makes verify/gaps git status return empty on slow git. Fix: timeout only for card_timeline and archive's read-only show. Should: pane_data shipped cap 40 -> my call 200 + note in spec; status reads only first Shipped paragraph -> read whole section. Accepted (my call): open panel refetch only on column/phase/plan change. Ship-plan notes: fill ## Release before archive jira-board; rebase branch onto main (main has board commits), ff then.
- Final fix wave 2e404f6: git() timeout only for timeline/archive show; shipped cap 200 (+ spec item 7); status reads whole Shipped section (shows 4); drop-refusal toasts; CHANGELOG/README drag scope. selftest passed.
- builder check settled (6 my calls in spec: archive keeps ## Card line; legacy version tiles; slugs with -2; timeline union; this card ships with new archive flow; before no-op/409 snap back)
- plan written: T1 board data, T2 archive cmd, T3 /api/card, T4 move before, T5 SKILL/flows/README, T6 columns+search, T7 panel, T8 DnD, T9 changelog + backfill rehearsal
- design written (archive scratchpad at ship to docs/superpowers/cards/, structured Shipped line, /api/card, columns, panel, pointer DnD incl. Backlog reorder via before:, client search, timeline from git, v0.4.0)

## Decisions

- my call: Size project (new UI, card-details API, keeping card history after ship, drag and drop).
- my call: builds on the v0.3.0 pages (shipped 2026-11-28).
- my call: DnD = Backlog<->Blocked + reorder inside Backlog (adds `before:` to /api/move); Doing/Shipped never drop targets.
- my call: persistence = archive scratchpad at ship (board.py archive) + structured Shipped line; one-off backfill of browser-pages-ux from git; 0.1/0.2 show CHANGELOG only.
- my call: timeline from git log of backlog.md commits whose subject has the title.
- my call: backfill of browser-pages-ux and this card's archive run on main at ship (backlog.md lives on main).
- my call: same conventions as v0.3.0 (stdlib, no build, no external requests, CSP default-src 'self', selftest, CHANGELOG, scripts/release.sh).

## Open findings

none

## Tests

selftest passed on 2e404f6 (worktree).

## External state

v0.3.0 released and pushed (tag v0.3.0). User's web board server runs from installed plugin 0.2.0 (now serving the repo's v0.3.0 board.py, port 53816, restarted at user's request).

## Notes

- Subagent rules: NEVER pkill/killall; never board.py serve/serve stop from a worktree or the main checkout (board.py resolves a worktree to the main checkout); servers only in throwaway copies with their own git init, killed by pid. No `timeout` binary on this mac.
- Playwright + Chrome works for browser checks (used in v0.3.0).
- Shipped cards today are only a prose clause in ## Shipped; the scratchpad is deleted at ship (git history keeps it); spec and plan stay in docs/superpowers/.

## Release
v0.4.0 (2026-11-28). Commits c7b2a42..d6a81b6 on main (branch feat/jira-board). Released with scripts/release.sh 0.4.0.
