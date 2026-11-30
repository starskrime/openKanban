# Selftest audit, 2026-11-29

Card "Prune the selftest". Goal: one solid check per real behaviour; drop the rest.
Every drop is a pure assert (or a self-contained loop or block) with no side effect the later checks rely on.
Most of the selftest is real behaviour (git safety, locks, gates, ship, web API), so the cut is modest:
the checks that stayed each fail if their behaviour breaks.

## Numbers

| | before | after |
|---|---|---|
| lines in `skills/kanban/tests/*.py` | 5296 | 4442 (first pass 5152) |
| `grep -c assert` total | 1356 | 1084 (first pass 1292) |
| selftest wall time | about 2 min (137 s measured after pass 1) | 98 s |

## Drops per module

Reasons: duplicate (covered by the named check), dead, harness, doc-wording, trivial.

### test_git_safety
- Doc-wording block "briefs, Never rule, changelog" (phrases in SKILL.md and flows/*.md, `[0.20.0]` changelog line, Live checklist, step 7/8 wording, lean flow wording): doc-wording. Replaced by one small check that SKILL.md and the four flows exist and name `board.py move`, `retro`, `archive`.
- Greps of `web/board.js` and `web/app.css` strings (the `innerHTML` guard stays: one loop over `web/*.js` in the docs check) (done checklist, tab roles, keyboard keys, CSS rules) in the same block: trivial (implementation detail of the page markup).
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
- setup.js / setup.html greps for the parallel field: trivial (markup; the `innerHTML` guard is the loop in test_git_safety). The setting default, max, bad values and `Board.limit` stay.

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

## Second pass (lead's call: variants and old-bug regressions go when one representative check covers the path)

### Time per call, before the second pass (seconds, one run; top 15)

| s | call | asserts |
|---|---|---|
| 24.8 | check_10 (steps, evidence, archive, retro, status) | 134 |
| 13.0 | selftest_parallel_ship | 55 |
| 12.1 | check_12 (Definition of Ready/Done, approval gates, notify, digest, metrics) | 89 |
| 10.2 | check_01 (board basics: config, hook, lead lock, pause, verify) | 143 |
| 8.8 | check_15 (safe writes: pause/resume commit rules) | 28 |
| 8.4 | check_17 (cleanup branch) | 76 |
| 8.4 | check_05 (web API) | 221 |
| 6.2 | selftest_board_lock | 14 |
| 5.8 | check_02 | 11 |
| 5.5 | selftest_paths | 38 |
| 5.0 | check_08 (setup/config page) | 47 |
| 4.9 | check_11 | 36 |
| 4.8 | check_13 | 19 |
| 3.5 | selftest_parallel_web | 7 |
| 3.1 | selftest_move | 33 |

After the second pass: check_10 13.3 s, check_01 9.7 s, selftest_parallel_ship 8.6 s, check_17 8.3 s, check_12 8.2 s, check_15 7.6 s, check_05 6.9 s; total 98 s. The time is in real git repos and real processes (ship, lock waits, cleanup), which are the safety checks, so it falls less than the assert count.

### Drops (all variants, none guarding a path no kept check exercises)

- test_archive_steps: step table and enforcement loops cut from four frameworks to superpowers plus bmad (speckit, none: duplicate of the same engine; their step lists are still smoke-checked by the "other frameworks" loop for speckit and bmad); `adopt` block (duplicate: the evidence-rebase checks and `--skip-planning`); hot fix, size small, small-no-planning blocks (variants of the step list check); finishing-a-development-branch, red result, retro-unnamed-skipped, fix wave, asked-after-release-date blocks (variants: the enforcement loop and the back-compat/lean-default blocks cover the same ship refusals); bmad file-ctime check and speckit specs-folder proof (framework variants); evidence "no Release / Evidence last / backticks / master-only" block (variant of the first evidence block, which stays); brief pastes accepted lessons and the Agent-reminder-once block (variant of the brief block). Kept: the step engine order, the pair, evidence, rebase after the log, back-compat and lean default (real starting state), archive writes nothing on failure.
- test_web_server: start-button listener heartbeat variants, the fake `add_event` round trip (harness), refused start on a running pause (duplicate of the paused-with-Doing refusal); Task 3 Delta and R move variants and the second dirty-file refusal in Task 4 (duplicates; the quoted-title block/unblock with Prompt kept); "reason with a dot" block (duplicate of Task 3 block and unblock); the held-card review wave (Q, O, R) and non-Latin title adds (variants; hold happy path, stale title, uncommitted refusal and release kept); review-fix-wave blocks for blocked removal, Shipped rename, nested prompts, odd titles and unknown slug (duplicates of the edit/remove validation above; same-title Doing byte-identical and stale slug kept); the hand-written invalid Accept block was restored after review (only test that `/api/edit` refuses it and leaves the line intact); Config page ready/done list asserts (duplicate of `check_setup` in test_gates_metrics); framework-change refusal loop cut from four columns to two.
- test_gates_metrics: Definition of Ready variants (every item named, trimmed list, invalid Accept), two of five done-list refusals, the release-only done check, check_setup list-order asserts, approval gate extras (unlisted gate, exit-2 errors), dependency and migration file-pattern permutations (one hit and one miss each), digest `since` variants; the reopened/follow-up metrics blocks; the whole `check_13` card_story and archive-regression block (huge prompt cap, slug past 40, timeline order: duplicate of the card modal and `/api/card` checks; archive `--from` without backlog.md: duplicate of the archive_steps `--from` failure check).
- test_parallel: ship version tag permutations (v0.100.0), the default-done-list real ship, bump(max(tag, plugin.json)) block, "more cards than parallel" (duplicates of the version and done checks); hook slug variants (`a`/`a-2`, dotted slug); a second full pause after a partial one; lower-N-from-3-to-1 pick; pairs loops cut from four frameworks to two.
- test_git_safety: web move case 3 (duplicate of case 2), resume with uncommitted Draft (duplicate of pause now), CRLF commit (trivial: one-line diff), web pause with uncommitted Draft (duplicate of the direct check), cleanup case 5 (stale worktree record: only test of `git worktree prune`) and case E (master fallback in `default_branch`) were restored after review, card_story Retro block (duplicate of retro block), lessons edited-text / cap / hidden-characters cases (variants; accept, reject, twice, dirty file kept).
- test_board_basics: Accept card-parse asserts beyond raw items and "never sets a field"; plan boxes fallback; vendor-waits and title-with-no-Doing cases; tokens and last_kanban_session block (duplicate of test_tokens); the "card with scratchpad but no Board line", "a real board is a board", "Board: only a switch" loops (variants of the heading-level case); takeover loop cut from three prompts to one.
- test_paths: lead lock held across a move (duplicate of selftest_parallel_claims), steps lookup / add-card duplicate in every column (duplicate of the web add duplicate refusal and archive_steps lookups).

Unused imports left by these drops were removed. The runner is unchanged except for the earlier removal of `selftest_inflight`.

### Not reached
check_10 (still the slowest), check_01, check_15, check_17 and check_05 keep most of their asserts: each remaining block is a data-loss, git-safety, lock or auth check, or a command's only coverage. A third pass would need the lead to say which of those to give up. The 50% assert target was not met (1356 to 1084, 20%).
