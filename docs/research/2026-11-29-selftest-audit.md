# Selftest audit, 2026-11-29

Card "Prune the selftest". Goal: one solid check per real behaviour; drop the rest.
Every drop is a pure assert (or a self-contained loop or block) with no side effect the later checks rely on.
Most of the selftest is real behaviour (git safety, locks, gates, ship, web API), so the cut is modest:
the checks that stayed each fail if their behaviour breaks.

## Numbers

| | before | after |
|---|---|---|
| lines in `skills/kanban/tests/*.py` | 5296 | 5152 |
| `grep -c assert` total | 1356 | 1292 |
| selftest wall time | about 2 min | 137 s (the cuts are small asserts, not slow ship runs) |

## Drops per module

Reasons: duplicate (covered by the named check), dead, harness, doc-wording, trivial.

### test_git_safety
- Doc-wording block "briefs, Never rule, changelog" (phrases in SKILL.md and flows/*.md, `[0.20.0]` changelog line, Live checklist, step 7/8 wording, lean flow wording): doc-wording. Replaced by one small check that SKILL.md and the four flows exist and name `board.py move`, `retro`, `archive`.
- Greps of `web/board.js` and `web/app.css` strings (done checklist, tab roles, keyboard keys, CSS rules) in the same block: trivial (implementation detail of the page markup).
- Kept: the version vs CHANGELOG check (release safety), the `_reminded` check, all cleanup checks.

### test_board_basics
- `SKILL.md` Accept-at-sizing loop over SKILL.md and four flows: doc-wording.
- `SKILL.md` Resume / exit 2 / no self-approval phrases: doc-wording.
- "build done / review done / commit before any long wait" in SKILL.md: doc-wording.
- set-model "regular settings.json keeps 0644": duplicate (the symlink check just above asserts the same mode).
- set-model alias loop (`opus[1m]`, `default`, ...): trivial (name whitelist, the unknown-name refusal and the full-id check stay).
- `optimized` Card with Prompt text not overriding fields: duplicate (`dotted` and `accepted` Cards assert the same field-parsing rule).
- Added: one check that `tools` and `updates` print their lists (no check covered them).

### test_web_server
- `X-Content-Type-Options`, `Referrer-Policy` and css Content-Type asserts: trivial (the CSP check and the 403 header check stay).
- project_name loop over four clean remote URL forms: duplicate (the second loop covers `.git`, ssh, credentials, query, percent-encoding).
- `/graph` no-graphify second `graph is False` assert: duplicate (line below it). `/graph` Referrer-Policy: trivial.
- `**Beta**` not in text and the board re-read after a rename: duplicate (the rename assert above).
- Accept validation loop with message text: duplicate (the later loop asserts the same 400s; hand-written invalid line check stays).
- Board page has both in-flight column ids: trivial (markup).
- SKILL.md teaches `Note (you,`: doc-wording.
- Lessons modal dialog/button ids, text-only segment, `s.retro`: trivial (markup greps). The header-control checks (Pause menu, Start, Resume, idle pill in every state) stay.
- `.pausemenu` / `.pill--idle` CSS present: trivial.
- setup.js wording lines, SKILL.md "via setup or the Configuration page": doc-wording. `node --check` and the Configuration button check stay.

### test_gates_metrics
- setup.html / setup.js ids for the ready and done lists: trivial (markup).

### test_parallel
- board.js `innerHTML`, `data.limit` and `column_id` greps: trivial. The COL_ID mapping check stays.

### test_locks
- setup.js / setup.html greps for the parallel field: trivial (markup). The setting default, max, bad values and `Board.limit` stay.

### test_moves
- `selftest_inflight` (whole function: model accessors for Ready for review and QA, old files): duplicate (`selftest_move` moves a card into every column and reads old files; `selftest_paths` reads `inflight()` in each column).

### test_archive_steps
- Step table row `("", ...)`: duplicate of the `"none"` row (same plain steps).
- `_steps_satisfied` repeated-slot asserts: duplicate of `selftest_pairs`, which tests the same helper.

### test_paths
- `pane_data(...)["doing"]["title"]`: duplicate of the `column` assert above it.
- `remove_card_any` with an unknown slug raising: trivial (the CLI move/approve refusals cover it).
- `METRICS_COLS == (...)`: trivial (a constant).

### test_tokens, support, __init__
- Nothing dropped. `__init__` no longer imports or calls `selftest_inflight`. Helpers left unused by the drops (imports `glob`, `WEB`, `KANBAN_DIR`, `BoardError`, `INFLIGHT`, `SKELETON`, `METRICS_COLS`) were removed.

### Not dropped on purpose
Git safety (never push or merge wip, worktree cleanup), locks and lead claims, pause and gate, ship and release, data loss (failed commit restores bytes), the web server's token and host checks, concurrency (two pickers, two ships, event claiming), and the real-starting-state checks (`selftest_parallel_real_state`, the steps back-compat cases).

## Command and hook coverage

| command | check that still covers it |
|---|---|
| init, gitignore | test_board_basics `check_01_setup` |
| config, tools, updates, set-model | test_board_basics `check_01_setup` |
| status, json, recall, title, verify | test_board_basics `check_01_setup`/`check_02`, test_parallel `selftest_parallel_status` |
| pick, gate | test_board_basics, test_parallel `selftest_parallel_pick`, test_paths |
| pause, pause now, resume | test_board_basics, test_parallel `selftest_parallel_pause`, test_git_safety `check_15` |
| add, approval, approve | test_web_server `check_05`, test_gates_metrics `check_12`, test_paths |
| move | test_moves `selftest_move`, test_web_server `check_05` |
| archive, evidence, step, brief, retro | test_archive_steps `check_10`, `check_11` |
| lessons | test_archive_steps `check_10`, test_git_safety `check_17` |
| ship | test_parallel `selftest_parallel_ship` |
| cleanup | test_git_safety `check_16`, `check_17` |
| notify, metrics | test_gates_metrics `check_12`, `check_13` |
| tokens | test_tokens `selftest_tokens` |
| serve, web-url | test_web_server `check_03` to `check_08` |
| update-check | test_gates_metrics `check_13` |
| version | test_parallel `selftest_parallel_ship` (versions), test_git_safety (changelog) |
| selftest, prompt | the runner itself (`tests/__init__.py`); prompt in test_board_basics and test_web_server (`/api/edit` prompt) |
| hook (PreToolUse) | test_board_basics, test_parallel `selftest_parallel_hook`, `selftest_parallel_real_state` |
