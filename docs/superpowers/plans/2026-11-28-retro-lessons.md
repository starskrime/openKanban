# Retro and lessons learned fed back to the agent Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** A `## Retro` block at ship with lesson candidates, a user-approved `.claude/kanban-lessons.md` that every brief includes, and accept/reject from `board.py lessons` and a web Lessons modal.

**Architecture:** `skills/kanban/board.py` gets `retro`, a lessons reader/writer, `lessons` CLI and `/api/lessons`; `web/board.html|js|css` get a header button and a dialog; SKILL.md and flows carry the brief and Never rules.

**Tech Stack:** Python 3 stdlib; plain HTML/CSS/JS; git CLI (list args).

**Spec:** `docs/superpowers/specs/2026-11-28-retro-lessons-design.md`.

## Global Constraints
- No dependency, no build, no external request; CSP `default-src 'self'` unchanged; token header and Host check on the new routes; all card and lesson text via `textContent` / `.value`, never `innerHTML`.
- Lessons file: 30 lines max in total, text <=160 chars, one line per lesson; at most 2 candidates per retro; ids are `L` + 6 hex.
- Only `board.py lessons accept|reject` (user) write the lessons files; the agent never does. No model call in `board.py`.
- Writes use temp file + `os.replace`, then `git commit -- <path>`; refuse when the file is dirty or during a rebase or merge.
- Tests live in `board.py selftest`: `python3 skills/kanban/board.py selftest` ends with `board.py: selftest passed`.
- Subagent safety: NEVER `pkill`/`killall`; never `board.py serve`/`serve stop` from a worktree or the main checkout; browser checks only on a throwaway copy with its own `git init`, killed by pid. No `timeout` binary.
- Commits `v0.20.0: <what>` per task.

## Review Focus
1. A candidate that is already accepted or rejected never reappears (Task 2 test).
2. Accept at the cap, a dirty lessons file and a mid-rebase tree change nothing and say why (Tasks 2, 3).
3. Lesson text with backticks, `<script>`, a newline or 500 chars is refused or stored as inert one-line text; the web shows it as text (Tasks 1, 2, 4).
4. The agent has no path to write the lessons files (Task 5).
5. A story archived before 0.20.0 (no Retro) still loads and `lessons` ignores it (Tasks 1, 2).

---

### Task 1: `board.py retro` and the Retro block in stories
**Files:** Modify `skills/kanban/board.py` (`evidence` ~L1052 as the model, `KEEP` L905, `STORY_KEYS` ~L1098, `main` ~L1322, usage docstring); Test: `selftest`.
**Interfaces - Produces:** `retro(root, slug, line, candidates) -> str` writes `## Retro` (before `## Release`, replacing an older one): `- Slowed us: <line>`, fact lines (fix waves, open findings at ship, Blocked waits), then `Lesson candidate: <text>` per candidate; `lesson_id(text) -> "L" + 6 hex` (sha1 of lowercase, punctuation stripped, whitespace collapsed); `check_lesson_text(text) -> str` (trim, one line, 10-160 chars, no backtick; else `BoardError`). CLI `board.py retro <slug> --line "<..>" [--candidate "<..>"]...`. `card_story` returns `retro`.
- [ ] Step 1 tests: `test_retro_writes_block_before_release` (block sits between Evidence and Release; second run replaces, one block); `test_retro_candidate_limits` (3 candidates -> exit 1, file unchanged; text of 9 chars, 161 chars, with a backtick, with a newline -> `BoardError`); `test_lesson_id_stable` (`"Use set -e."` and `"use  SET -e"` give the same id; different text differs); `test_retro_facts` (a Done line `fix: x` counts 1 fix wave; open findings text appears); `test_archive_keeps_retro` (archived story contains `## Retro`); `test_story_has_retro` (`card_story` returns the block; an old story without one returns `""`); `test_retro_no_scratchpad` (exit 1).
- [ ] Step 2 run -> fail. Step 3 implement. Step 4 run -> pass. Step 5 commit `v0.20.0: board.py retro writes a Retro block with lesson candidates`.

### Task 2: Lessons store and `board.py lessons`
**Files:** Modify `board.py` (new `lessons_data(root)`, `lessons_accept`, `lessons_reject`, `main` dispatch, docstring); Test: `selftest`.
**Interfaces - Consumes:** Task 1 `lesson_id`, `check_lesson_text`. **Produces:** `lessons_data(root) -> {"accepted":[{id,text,cards}],"candidates":[{id,text,count,cards}],"rejected":N,"used":N,"cap":30}` (candidates from `docs/superpowers/cards/*.md` `## Retro` `Lesson candidate:` lines, minus accepted and rejected ids, count desc then newest card); `lessons_accept(root, id, text=None)`, `lessons_reject(root, id)`; files `.claude/kanban-lessons.md` (format in the spec) and `.claude/kanban-lessons-rejected.txt`. CLI `board.py lessons [--json]`, `lessons accept <id> [--text T]`, `lessons reject <id>`; errors exit 1. Dirty target or rebase/merge raises `BoardError` with a `conflict` marker the API maps to 409 (same convention as `save_board`).
- [ ] Step 1 tests: `test_lessons_counts_across_cards` (same text on 2 stories -> one candidate, count 2, both slugs, ranked above a count-1); `test_accept_appends_and_commits` (line `- <text> [Lxxxxxx] (a, b)` appended, header created if missing, commit `lessons: accept Lxxxxxx`, candidate gone); `test_accept_edited_text` (`--text` replaces text, id unchanged, over 160 -> error); `test_reject_records_and_hides` (line in rejected file, never listed again, committed); `test_accept_at_cap` (28 lessons present -> error mentioning full, file unchanged); `test_accept_twice_and_unknown_id` (exit 1, nothing changed); `test_dirty_lessons_file_refused` (uncommitted edit -> refused, edit kept); `test_story_without_retro_ignored`; `test_lessons_cli_json_shape`.
- [ ] Step 2 run -> fail. Step 3 implement. Step 4 run -> pass. Step 5 commit `v0.20.0: board.py lessons lists, accepts and rejects candidates`.

### Task 3: `/api/lessons`
**Files:** Modify `board.py` (handler block ~L2244-2290, next to `/api/approve`); Test: `selftest` web section (~L3098+, `call(srv, tok, path, body)` helper).
**Interfaces - Consumes:** Task 2. **Produces:** `GET /api/lessons` -> `lessons_data`; `POST /api/lessons {action, id, text?}` -> `{"ok": true}`; 400 for unknown action/id, bad text, full; 409 for dirty or mid-rebase; token and Host as the other routes; the POST reaches Claude as a web board change like `/api/approve` (copy its event call).
- [ ] Step 1 tests: `test_api_lessons_get_needs_token` (no token 403; shape keys present); `test_api_lessons_accept_reject` (accept -> 200, then GET shows it under accepted; reject -> 200, not listed); `test_api_lessons_bad_input` (action `drop` 400, unknown id 400, 161-char text 400, id `../x` 400); `test_api_lessons_dirty_409`; `test_api_lessons_event_written` (a web-change event is logged like approve).
- [ ] Step 2 run -> fail. Step 3 implement. Step 4 run -> pass. Step 5 commit `v0.20.0: /api/lessons`.

### Task 4: Web Lessons modal
**Files:** Modify `skills/kanban/web/board.html` (header button `#lessons-btn` + count, `<dialog id="lessons" class="dm">` with close button, `#lessons-body`), `web/board.js` (open, load, render, accept/reject, toast; reuse the card modal's open/close/focus pattern near `openCard` ~L1089), `web/app.css`; Test: `selftest` (static checks) plus a browser check.
**Interfaces - Consumes:** Task 3 API. **Produces:** button shows open-candidate count (hidden at 0), refreshed with the board poll; modal lists Candidates (editable input, count, slugs, Accept, Reject) and Accepted (`n/28`); empty state text; after an action reload and toast; errors in the form's error line.
- [ ] Step 1 tests: `test_page_has_lessons_ui` (html contains `id="lessons"` dialog and button; js has no `innerHTML` near the lessons code; the static-file test for the page still passes).
- [ ] Step 2 browser check on a throwaway copy (own `git init`, two archived stories with the same candidate, started with `board.py serve` there only, killed by pid): button shows 1; modal opens; candidate shows count 2 and both slugs; edit the text and Accept -> appears under Accepted and `.claude/kanban-lessons.md` has the line and a commit; add a `<script>x</script>` candidate and see it as text; Reject hides it; Escape closes and focus returns to the button; 390px width has no horizontal scroll; keyboard-only Tab order reaches Accept and Reject.
- [ ] Step 3 implement, step 4 run selftest and browser check, step 5 commit `v0.20.0: web Lessons modal`.

### Task 5: Briefs, Never rule, flows, docs, CHANGELOG
**Files:** Modify `skills/kanban/SKILL.md` (step 8 L117, brief rules near L93-98, `## Never` L197), `skills/kanban/flows/{superpowers,plain,speckit,bmad}.md` (the brief sentence and the ship paragraph, e.g. plain.md L17, L25), the pre-tool hook in `board.py` (`hook()` ~L873) if `approve` is enforced there, `README.md` (commands and web board), `CHANGELOG.md` (`## [0.20.0] - 2026-11-28`, Added); Test: `selftest`.
**Interfaces - Consumes:** Tasks 1-4. **Produces:** one line in each flow and SKILL.md: the lead reads `.claude/kanban-lessons.md` when it exists and pastes it into every brief with the CLAUDE.md rules; step 8 runs `board.py retro` after `## Release` and before `archive`; Never: the agent never writes the lessons files or runs `lessons accept|reject`. The release tag and `release.sh` are the lead's.
- [ ] Step 1 tests: `test_flows_mention_lessons_and_retro` (SKILL.md and every flow file contain `kanban-lessons.md`; SKILL.md step 8 contains `board.py retro` before `board.py archive`); `test_never_rule_text` (Never section names `lessons accept`); `test_hook_denies_lessons_write` (a Bash call that redirects into `.claude/kanban-lessons.md` or runs `board.py lessons accept L123456` is denied on a Doing card, mirroring how `approve` is treated; if `approve` has no hook test, write the test against the same behaviour and state it); `test_changelog_has_0_20_0`.
- [ ] Step 2 run -> fail. Step 3 implement. Step 4 run `python3 skills/kanban/board.py selftest` -> pass. Step 5 commit `v0.20.0: briefs carry lessons, Never rule, docs and changelog`.
