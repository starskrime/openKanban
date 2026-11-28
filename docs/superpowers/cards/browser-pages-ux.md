# Scratchpad: Browser pages UI/UX review and redesign

## Card line

- ~~**Browser pages UI/UX review and redesign**~~ (asked 2026-11-28) — user: "I want you to first understand the whole project, and then we need to improve the UI and UX of the pages of which opens in browser. For example, Kanban board, or for browser Kanban setup. That was just go over, review it, make a UX UI is correct, and this solution is correct. It follows best practices, and work on a good design of this.". Size: project. Phase: review. Branch: browser-pages-ux. Spec: `docs/superpowers/specs/2026-11-28-browser-pages-ux-design.md`. Plan: `docs/superpowers/plans/2026-11-28-browser-pages-ux.md`. Scratchpad: `docs/superpowers/scratchpads/browser-pages-ux.md`.
  Prompt: First understand the whole kanban plugin (board.py, how it serves pages, the commands and skills around it, and what each page is for), then review and improve every page that opens in the browser, with the live kanban board (board.py serve) and the setup page (board.py serve --setup) as the main examples. Check each page for UI and UX correctness and for whether the underlying solution is correct and works as intended. Fix what is wrong or weak so the pages follow web UI and UX best practices (clear hierarchy, readable layout, usable controls, sensible states, accessibility) and have a good, coherent design. Done when every browser page has been reviewed, the problems found are fixed, and each page loads and works in the browser. Follow this plugin repo's existing conventions (CHANGELOG, selftest, release habits) while doing it.

## Card

user: "I want you to first understand the whole project, and then we need to improve the UI and UX of the pages of which opens in browser. For example, Kanban board, or for browser Kanban setup. That was just go over, review it, make a UX UI is correct, and this solution is correct. It follows best practices, and work on a good design of this."
Asked 2026-11-28. Size: project. Spec: docs/superpowers/specs/2026-11-28-browser-pages-ux-design.md (review: ...-ux-review.md). Plan: docs/superpowers/plans/2026-11-28-browser-pages-ux.md (8 tasks).
Follow-up (2026-11-28, in chat): "current project is actually maintains Claude Kanban plugin... we're in the root of this repo and we're maintaining. Follow the best practices from previous one and continue."

## Prompt

First understand the whole kanban plugin (board.py, how it serves pages, the commands and skills around it, and what each page is for), then review and improve every page that opens in the browser, with the live kanban board (board.py serve) and the setup page (board.py serve --setup) as the main examples. Check each page for UI and UX correctness and for whether the underlying solution is correct and works as intended. Fix what is wrong or weak so the pages follow web UI and UX best practices (clear hierarchy, readable layout, usable controls, sensible states, accessibility) and have a good, coherent design. Done when every browser page has been reviewed, the problems found are fixed, and each page loads and works in the browser. Follow this plugin repo's existing conventions (CHANGELOG, selftest, release habits) while doing it.

## Done

- review written (23 findings: B1-B11, U1-U12)
- design written (approach 2: shared app.css + board.js/setup.js, strict CSP), builder check settled (7 my calls in spec)
- T1 f961290: STATIC allow-list, security headers, X-Token only, project field, shipped_versions (status keeps old 'X.Y.Z label' format to match its selftest; pane_data 'X.Y.Z (label)'; pane_data `shipped` kept until T6). selftest passed.
- T1 review: approved. Fix round 22af239: tests for Referrer-Policy and v-prefixed status (status assert weak: also passes on old regex; shipped_versions assert covers the prefix).
- T2 4c7beb7: /api/pause|resume reply {ok,state,message}, event only on change, send outside lock, live_pid() helper shared with serve stop, serve refuses second server.
- T2 fix 8afef45 (test read resume event). T2 review: approved, no issues.
- T3 2d38c7b: move_card(frm, reason), Waits-on clause replace/strip, unblock to bottom, unread_events claims via os.replace.
- T3 test fixes e23291a. T3 review: fix needed (Waits regex: dotted reason leaves '2.'; 'Waits on' inside user quote mangled; minor: crash-leftover branch can lose an event). Fix round = one implementer dispatch together with T4 code.
- T3 fix round + T4 a21a541: Waits regex (?<=\.)\s+Waits on [^\n]*?\.\s*$; crash-leftover via .reading.new; fresh, release_commands, /api/ping, SETUP_IDLE=300, wait_setup(srv), exit_code default None; setup.md step 0 5-min note. selftest passed.
- T4 review: fix needed (blank release pattern matches all; Waits strip misses lines ending in quote; .reading.new leftover). Fix round done 7b77706 (selftest passed). my call: Waits regex now only matches the board's own 'Waits on user:' marker.
- T5 bb7e659: app.css tokens/components (+ .page--narrow, tint tokens), favicon.svg; min contrast 4.56 light / 5.23 dark (scratchpad contrast.py). T5 review: fix needed (disabled hover inherit, mobile toast overlap, search input 44px). Fix round folded into the T6 implementer as its own commit.
- T5 fix ed176a6; T6 e429adf board.html/board.js (+app.css bits; pane_data `shipped` removed). Browser-verified via Playwright+Chrome on scratchpad copy t6copy: block/unblock by keyboard, pause-now confirm, reload, no-token state, no console errors. Screenshots scratchpad/board-*.png. Lead saw: 'Held: true', '0 of 34 tasks', 'Size: ?' -> in T6 review.
- T6 review: fix needed, 8 findings: (1) hold bool->reason string; (2) plan progress counts step boxes -> count ### Task headings, done = tasks with all boxes ticked, fallback box count; page hides bar when done==0 and shows 'N tasks planned' (my call); (3) hide Size/Phase '?'; (4) focus lost after actions -> focus destination section heading / header action; (5) after() reload dropped while poll in flight -> pendingReload; (6) toast hidden attr -> keep live region, :empty hidden; (7) first-load failure stays 'Loading' -> offline pill; (8) drop aria-haspopup on Block….
- T6 fix round 3f8e188: all 8 findings fixed; browser-verified (held reason, 'N tasks planned', no ? chips, focus to section heading, toast live region, offline with no data, no aria-haspopup). Screenshots scratchpad/board-fix-*.png.
- T6 test cleanup 97315f0; selftest passed. T6 done.
- T7 c2836fd setup.html/setup.js (+app.css setup block). Browser-verified on scratchpad/t7copy: fresh preselect, keyboard save, one request on double submit, JSON line has release_commands, inline cancel confirm. Screenshots scratchpad/setup-*.png. T7 review: fix needed, 7 findings (suggest skips built-in blocked cmds; notes beside buttons; save errors near Save; 'after Save' panel accurate to setup.md; \b only at word edges; unknown saved model kept as '(current)'; mode column width). Fix round c0f15df, browser-verified (scratchpad/setup-fix-*.png).
- T8 dfc2a58 CHANGELOG [0.3.0] + README. my call: no separate T8 review; final review checks docs claims against code.
- Drift check: no blocker; prompt corrected (added the follow-up: repo conventions). Only 2 browser pages exist. Keyboard paths were checked by T6/T7 implementers (Block… by keyboard, keyboard-only setup save).
- Final review (opus): fix needed. Must: setup.js:277 ping skips hidden tabs -> setup cancelled after 5 min in background. Should: board.py:464 blocked_waits reads user quote (use c.fields); board.js:261,264,243 action buttons need card title in accessible name; CHANGELOG v-prefix wording. Nice: board.py:433 hold reason runs to line end / bare HOLD empty; board.js:177 offline disables only header; #sentence not live region; board.py:743/749 rename-claim microsecond race (my call: accept, not fixed).
- Final fix wave 3b9ae22 (items 1-6, 8; blocked_waits uses c.fields or text after last quote). selftest passed; browser-rechecked.
- plan written: T1 static+headers+token+shipped_versions, T2 pause/resume replies+lock+pid, T3 moves from/reason+events claim, T4 setup fresh/release_commands/ping, T5 app.css, T6 board page, T7 setup page, T8 docs+CHANGELOG

## Decisions

- my call: Size project (new design for 2 pages + serve routes in board.py).
- my call: this repo is the plugin source; edit repo files, never ~/.claude/plugins/cache.
- my call: follow prior release practice: commits "v0.3.0: ...", CHANGELOG [0.3.0] section, ship with scripts/release.sh 0.3.0 (bumps plugin.json, tags, pushes, gh release). Minor bump: user-visible UI change.
- design my calls listed inline in the spec (no DnD/undo/ETag/up-down; ping deadline 90s, no pagehide beacon; static files without token; X-Token header only on /api).
- my call: pid: refuse a second serve (spec), not kill the first (audit #12 suggested stop): refusing never kills a server someone else uses.
- my call: no dirty-file check on web Pause (audit #7): pause is the safety switch and must always work.
- my call: stdlib only, no build step, no external CDN/fonts (pages are local, token-protected; plugin ships plain files).

## Open findings

- Scoped check: all 7 fixed. Accepted (not fixed): board.py:464 user quote with inner quotes on a card with no Size: may split mid-quote; board.py:743/749 events rename microsecond race.
- T1 minor: pane_data still returns `shipped` count (board.html reads it); drop in T6.

## Tests

selftest passed on 3b9ae22 (worktree). Note: until T6/T7 the old inline-script pages are blocked by the new CSP. Command: python3 skills/kanban/board.py selftest (from scripts/release.sh:14; config tests empty, no CLAUDE.md).

## External state

not pushed. Last release v0.2.0. Web board server running for the user (/kanban web, now port 50609, restarted twice) from the installed 0.2.0 copy.
Side task (not this card): ponytail audit done (session scratchpad audit.md, 14 findings). Folded into plan: audit #4 (events on change), #5 (shipped versions), #9 (events claim). Others not this card's scope; offered to user as cards.

## Notes

- 13:46 the user's /kanban web server (main checkout) was stopped by a stray `serve stop` (likely a subagent); restarted by lead. Cause: subagent ran `pkill -f "board.py serve"` (twice). Briefs: NEVER pkill/killall; stop only your own server by its pid, from inside the throwaway copy.
- No `timeout` binary on this mac: briefs must not use it.
- New backlog cards added mid-card (not this card): Jira-style web board (DnD, details panel, search), and 7 audit cards (docs/audits/2026-11-28-repo-audit.md).
- Pages: skills/kanban/web/board.html (61 lines), skills/kanban/web/setup.html (62 lines). Server: board.py make_server L847, route L891, serve L939, check_setup L802, move_card L753.
- board.py is 1495 lines; selftest at L1048.
- Repo == installed plugin 0.2.0 (diff -rq clean).

## Release

v0.3.0 (2026-11-28)
