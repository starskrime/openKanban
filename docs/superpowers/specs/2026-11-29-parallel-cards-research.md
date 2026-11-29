# Parallel cards research (read-only). Paths under /Users/bakirtalibov/Desktop/claude-kanban. B = skills/kanban/board.py

## 1. WIP-1 assumptions
- B:402-413 Board.inflight_all/inflight/doing: "doing" = FIRST in-flight card across Doing/RfR/QA (INFLIGHT order). Every `board.doing` caller silently becomes "first card" at N>1.
- B:419-421 stop_reason: pausing ends when `doing.title != last_card`; last_card is ONE title parsed from `Board: pausing ... after "X"` (B:377). N cards need N titles or "all drained".
- B:423-427 pad_reason: checks only the first card's scratchpad.
- B:550-553 status: "In flight: %d/1" hard-coded; B:552 "WARNING: more than one card in flight".
- B:568-596 pause/resume: one card named in message (B:575-581,595); B:601-605 pick/pause re-check; B:631,644 recall/gaps(B:468) take board.doing only; session_title B:644.
- B:600-620 pick: if board.doing -> print it and return (no second pick); "Next:" is just Backlog head. N>1 needs "pick while len(inflight)<N".
- B:1023-1038 move_inflight: refuses if >1 in flight unless slug is first ("fix the board by hand"). This is the v0.26.0 S2 refusal; also B:2429 gate WARNING.
- B:2425-2434 gate: reason from board.pad_reason/stop_reason, steps_gate_message on board.doing only. gate has NO slug arg; needs `gate <slug>`.
- B:903-920 lead_reason + B:923 write_lead + B:938 drop_lead: ONE file .claude/kanban-lead {card, session}; matches only board.doing.title. B:990-991 and B:2505-2507 write it from the hook / prompt.
- B:964-1000 hook (PreToolUse Agent|Task|SendMessage|Workflow|Bash): does NOT know which card a subagent belongs to. It only uses session_id vs lead file, board.stop_reason (global) and pad_reason (first card). No card identity in tool_input; only the description prefix (`other:`/`intake:`). Per-card binding needs a convention (e.g. description "card:<slug>:" ) or per-worktree cwd (call["cwd"] under .claude/worktrees/<slug>).
- B:3525-3527 web /api/start: refuses when any card in flight ("use Resume"). B:726-752 pane_data: single `doing` + single `column`/`col`; consumers: web/board.js:213,274,276,315,386-389 (renderNow draws one tile), :1010; hooks/register.tsx:106,134-135,227-235 (band: "D{doing?1:0}", "Nothing in Doing").
- B:3125-3200 notify, B:2541-2760 metrics: keyed by title/events, not by "the" doing; low risk, check events carry slug.
- B:1083-1105 move, B:1108 archive, B:1247 evidence, B:1587 step_brief, B:3209 approval: all take <slug>; already N-safe. Only `move` inherits the S2 refusal (B:1038). Approval/Blocked moves one card; pause "after X" semantics clash (see above).
- Docs: skills/kanban/SKILL.md:23 (Start ignored if any card in flight), :70-72 resume lines, :75, :77 "WIP limit 1: one card across Doing, RfR and QA, ever", :149 "With nothing in flight"; flows/superpowers.md (WIP 1 text); README. Selftests assert "In flight: 1/1", "more than one card in flight" (B:4076-4094, 3867-3873, 5468-5472).

## 2. Isolation risks (N=2)
- backlog.md on main: every move/pick/approval/archive/pause does a write_atomic + commit (B:214-300, move B:1083, Board.set B:430). NO board write lock exists: the only flock is per-slug scratchpad lock `.git/kanban-step-<slug>.lock` (B:1706-1718). Two lead processes doing read-modify-write of backlog.md lose updates. Needs a global `.git/kanban-board.lock` around Board read+save_board. git_retry (B:179-190) only retries index.lock.
- Move commits on main force the cards' branches/worktrees to rebase (seen last card); with N=2 each ship also moves main under the other card. Rebase+retest before merge is already the ship step; it just happens more.
- scratchpads: docs/superpowers/scratchpads/<slug>.md are per slug (OK) but are committed on main at checkpoints (SKILL.md:84): same index.lock/rebase churn.
- CHANGELOG.md and plugin.json version: both cards edit the CHANGELOG top section (merge conflict) and each picks "next version" at card time; scripts/release.sh:6-13 takes version as ARG, requires clean main, version > current, and a [X.Y.Z] CHANGELOG section, runs full selftest, then bumps plugin.json, commits, tags, pushes (release.sh:14-22). Two cards that both planned v0.29.0 clash. Fix: claim version at ship under the ship lock (read current, +minor/patch), and write the CHANGELOG section then.
- graphify-out/: gitignored (confirmed) but one shared graph.json in main checkout; rebuild hooks run on main only; two worktrees query a stale-but-read-only graph; `graphify update .` writes it: serialize or keep to main.
- ports: serve uses ThreadingHTTPServer(("127.0.0.1", 0)) (B:3555) = ephemeral; selftest web uses port 0 (B:4787-4800, 6684). No fixed ports found in board.py. Project tests (kanban.json "tests") may have fixed ports: per-card env needed only for those.
- selftest: 26 mkdtemp/TemporaryDirectory uses, ephemeral ports -> two concurrent selftests look safe from board.py. Real shared state: ~/.cache/openKanban update-check stamp (B:865), .claude/kanban-web.pid/.url (one board server per project, fine). release.sh runs selftest on main under ship lock anyway.
- git caches in git dir: `.git/kanban-step-<slug>.lock` per slug (fine); git index.lock on main: retried 5x0.2s (B:179-190), then BoardError "index.lock stayed busy" -> with N=2 concurrent leads this WILL surface; per-worktree index is separate (worktrees have own index), only main's is shared.
- .superpowers/sdd: ignored (B:828), lives in the worktree/main checkout? per plan; plan files are per card; low risk if created inside the card worktree.
- .claude/kanban-lead single file: second card's lead overwrites it -> first session denied by lead_reason (B:903-920). Hard blocker.
- Pause "after X" and `Board:` line is one global string in backlog.md.

## 3. Where `parallel` goes
- B:80-87 DEFAULTS: add "parallel": 1. B:3272 check_setup: validate int 1..N (say 1-4), copy into config (config dict B:3299-3304, same style as prompt_optimizer bool). load_config (B:755) merges over DEFAULTS, so old files get 1.
- web/setup.js (fields near framework/notify) + web/setup.html; Configuration page = same setup page via /api/config (v0.28.0). Existing selftest B:4268-4280 asserts config == DEFAULTS: update.
- .claude/kanban.json: add "parallel": 2 (project file; not required).

## 4. Smallest sound design
Keep as is for N=1 (default path unchanged): move/archive/evidence/step/approval (already slug-keyed), release.sh interface, pane_data shape for a single card (add `cards: []` alongside `doing`).
Change for N>1:
1. config `parallel` (DEFAULTS/check_setup/setup page); `Board.limit`.
2. Board.inflight_all stays; `doing` kept as first; add `doing_all`. Callers: pick (allow when len<N), status "n/N", gate <slug>, stop_reason/pause ("pausing" waits for ALL in-flight to leave; last_card -> list), pause now stops all, move_inflight drop S2 refusal when N>1 (keep when N==1), pad_reason for every card.
3. lead claim: .claude/kanban-lead.d/<slug> files (card, session); lead_reason checks the card derived from the call (cwd under worktree <slug> or `card:<slug>` prefix) instead of "the" doing; no match -> allow only for `other:`.
4. Global board lock: flock `.git/kanban-board.lock` around Board-read-modify-save_board (new, few lines near B:1706 helper).
5. Ship lock: `.git/kanban-ship.lock` held across rebase on main -> retest -> release.sh -> archive; version computed inside release.sh at ship (bump from current plugin.json; CHANGELOG section written at ship). Each card's CHANGELOG entry in its own file/fragment is nicer but bigger; minimal: write the section at ship.
6. UI: web renderNow loop over cards (board.js:386-389, 274-276), band register.tsx list, status text, SKILL.md/flows text, selftests.
7. Per-card ports/env: only document + pass slug env (KANBAN_CARD, PORT base+n) in step briefs (B:1587); board.py itself uses port 0.

## 5. Drift (prompt vs user words)
User: (a) setting for count of parallel running tickets, (b) whole ecosystem really isolated, no cross-effect. Prompt adds: default 1, "N=1 as today", rebase+retest before merge, versions claimed at ship, pause stops all, failure isolation - all derive from (b), fine. Added without user ask: "each in its own worktree and branch" (already existing practice, not drift), "per-card ports, servers, caches and env" (reasonable reading of isolation, but largely a no-op in board.py: ports are already ephemeral). Nothing dropped. Slight over-reach: "no shared files outside a card's worktree" is impossible (backlog.md, CHANGELOG, plugin.json are shared on main by design); should read "shared files only changed under a lock/at ship".

## 6. Size verdict
Project (spec + plan): touches the data model (inflight/lead/pause semantics), hooks, web UI, band, ship/release, and docs, ~10-14 tasks, plus needs a new concurrency lock and a real concurrent selftest. Not a feature-size card.
