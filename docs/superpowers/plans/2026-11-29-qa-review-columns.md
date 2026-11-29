# QA and Ready for review columns Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** backlog.md, `board.py`, the web board and the pane show Ready for review and QA as real columns between Doing and Shipped, with WIP 1 counted across Doing, Ready for review and QA.

**Architecture:** Two real sections, `## Ready for review` and `## QA`, join SKELETON. `Board.inflight()` returns `(card, column)` and `Board.doing` becomes a thin wrapper, so existing callers keep working and are audited one by one. A new `board.py move <slug> <doing|review|qa>` is the only way a card changes in-flight column (one write, one commit). Old files without the sections still load.

**Tech Stack:** Python 3 stdlib (`skills/kanban/board.py`), plain HTML/CSS/JS (`skills/kanban/web/`), `hooks/register.tsx`, SKILL.md and flow markdown.

**Spec:** `docs/superpowers/specs/2026-11-29-qa-review-columns-design.md` (read all of it, including "Builder check: settled"). The Doing-assuming path map is in its table and in `docs/superpowers/scratchpads/qa-review-columns.md` Notes.

## Global Constraints

- Stdlib Python only; web page obeys the CSP, card text written with `textContent`, never `innerHTML`; no new inline script.
- backlog.md is the source of truth; the `Board:` line is never hand-edited; one commit per backlog.md write.
- Section names exactly `## Ready for review` and `## QA`; SKELETON order Doing, Ready for review, QA, Backlog, Blocked, Shipped.
- `INFLIGHT = ("Doing", "Ready for review", "QA")`; WIP stays 1 across all three; status line `In flight: 1/1 (QA)` or `In flight: 0/1`.
- `cards()` returns `[]` for the two new names when absent; every other missing name still raises. No command rewrites an old file to add the sections except `move` on first use.
- Transitions: Doing to Ready for review; Ready for review to QA; Ready for review to Doing; QA to Doing; Doing to QA. Nothing else. `move` does not check logged steps.
- `pausing`: in-flight card keeps moving forward through ship. `paused`/stopped: forward moves refused, move back to Doing allowed.
- `archive` refuses the in-flight card unless it is in QA ("move it first: board.py move qa"). `evidence` and `approval <slug> ship` do not check the column.
- User cannot edit, remove, hold, reorder or drag a card in or out of either new column (server 409, same message as Doing).
- Approval to Blocked works from any in-flight column; approve returns the card to Backlog top, `Phase` kept (re-entry via Doing).
- Old backlog.md and archived stories (docs/superpowers/cards/*.md) keep loading.
- Tests: `python3 skills/kanban/board.py selftest` ends `board.py: selftest passed`; `node --check skills/kanban/web/*.js`; `claude plugin validate .`; `claude plugin test .`. Never run `board.py serve`.

## Review Focus

- Old backlog.md (no new sections) through every command (`status`, `status --json`, `pause`, `archive`, `approval`, web `board_cards`) must not raise; `cards("QA")` is `[]`.
- Hand-edited or merged file with two cards in flight: `doing` returns the first in INFLIGHT order, `status` and `gate` print "more than one card in flight", nothing is repaired, `move` still refuses a non-first slug.
- `move` on a card whose block has `Phase`, Branch, strike-through and indented lines: all bytes survive; the card is in exactly one section; a refused move leaves file bytes unchanged.
- A card that fails mid-`move` (git commit error): file and git state unchanged, no half-move.
- A title with regex or markdown characters, or two cards with the same title, resolved by `card_slug` rather than by prefix.
- Narrow terminal (80 columns): six-column status table wraps, does not truncate or crash.

---

### Task 1: Board model: sections, SKELETON, in-flight accessor, old-file read

**Files:**
- Modify: `skills/kanban/board.py` SKELETON (:118), `Board.cards` (:373), `Board.doing` (:394), selftest (:3525)

**Interfaces:**
- Produces: `INFLIGHT: tuple[str, ...]`; `OPTIONAL_SECTIONS = ("Ready for review", "QA")`; `Board.inflight(self) -> tuple[Card | None, str]` (column name, `""` when none); `Board.inflight_all(self) -> list[tuple[Card, str]]` (for the warning); `Board.doing` returns `inflight()[0]`.

- [ ] **Step 1: Write failing selftest asserts** (new function `selftest_inflight()` called from `selftest`)

```python
old = Board.parse(OLD_SKELETON_TEXT)          # fixture: the five-line pre-change skeleton, Doing/Backlog/Blocked/Shipped only
assert old.cards("QA") == [] and old.cards("Ready for review") == []
try: old.cards("Nope"); assert False
except BoardError: pass
new = Board.parse(SKELETON)
assert list(new.sections)[:3] == ["Doing", "Ready for review", "QA"]
for sec in INFLIGHT:                           # build text with one card under sec
    b = Board.parse(with_card(SKELETON, sec, "T"))
    assert b.inflight()[1] == sec and b.doing.title == "T"
two = Board.parse(with_card(with_card(SKELETON, "QA", "B"), "Doing", "A"))
assert two.inflight()[1] == "Doing" and len(two.inflight_all()) == 2
```

- [ ] **Step 2: Run `python3 skills/kanban/board.py selftest`.** Expected: FAIL (NameError INFLIGHT).
- [ ] **Step 3: Implement** the signatures above; `cards()` returns `[]` for `OPTIONAL_SECTIONS` missing from `self.sections`. Use the existing parse helper names in `Board.__init__`; check how the selftest builds boards and reuse it for `with_card`.
- [ ] **Step 4: Run selftest.** Expected: `board.py: selftest passed`.
- [ ] **Step 5: Commit** `board: Ready for review and QA sections, in-flight accessor`

### Task 2: `board.py move`, transitions, pause rules, archive QA guard

**Files:**
- Modify: `skills/kanban/board.py` (new `cmd_move`, CLI dispatch next to `archive`, `cmd_archive`), selftest

**Interfaces:**
- Consumes: `Board.inflight()`, `card_slug(card, taken)`, `save_board(root, text, message)`, `stop_reason()`.
- Produces: `move_card(board: Board, slug: str, target: str) -> str` (returns new backlog text, raises `BoardError`); `COLUMN_ARGS = {"doing": "Doing", "review": "Ready for review", "qa": "QA"}` (also accept the full column names); `TRANSITIONS = {("Doing","Ready for review"), ("Ready for review","QA"), ("Ready for review","Doing"), ("QA","Doing"), ("Doing","QA")}`; CLI `board.py move <slug> <doing|review|qa>`; commit message `board: "<title>" to <column>`.

- [ ] **Step 1: Write failing selftest asserts** (`selftest_move`)

```python
# legal: each of the five transitions yields one commit touching only backlog.md, card in target only
# illegal: same column, QA->Ready for review, Doing->Doing, a Backlog slug, a Shipped slug, an unknown slug
for bad in ILLEGAL: assert_refused(bad) and file_bytes_unchanged()
# old file: first move adds "## Ready for review" once (right after ## Doing), second move does not duplicate;
#           moving to QA from an old file inserts "## QA" after the previous in-flight section
# pause: state "pausing" -> doing->review allowed; state "paused" -> doing->review refused, review->doing allowed
# archive: card in Doing or Ready for review -> BoardError containing "move it first: board.py move qa"; card in QA -> archives
# Phase, Branch, Spec, Plan, Scratchpad lines and ~~strike~~ survive a move byte for byte
```

- [ ] **Step 2: Run selftest.** Expected: FAIL (`move` unknown).
- [ ] **Step 3: Implement `move_card`** (remove the block via `card_block`, insert at the top of target, create section if missing, single `save_board`) and the CLI branch; archive guard in `cmd_archive`; the "still in flight" errors name the column.
- [ ] **Step 4: Run selftest.** Expected: `board.py: selftest passed`.
- [ ] **Step 5: Commit** `board: move command, transitions, archive only from QA`

### Task 3: status, pane_data, metrics and the other Doing paths, message wording

**Files:**
- Modify: `skills/kanban/board.py` status (:505-530), pause/stop (:402, :451, :542-584), title/recall + `pad_reason` (:601-616), `pane_data` (:697-715), lead lock (:873, :893, :959, :2331), follow-up (:1962, :1971), steps gate (:2256), approval (:3033-3082), `METRICS_COLS` (:2363), cycle time (:2480-2506), label (:2574), selftest (update old-string asserts)

**Interfaces:**
- Consumes: `Board.inflight()` and `inflight_all()` (Task 1).
- Produces: `pane_data(board)` gains key `"column"` (`""` when none); `status --json` and `gate` output gain `"column"`; warning line `more than one card in flight`; helper `remove_card_any(board, slug) -> (text, Card)` that searches the three in-flight sections, used by approval and edit/remove/hold.

- [ ] **Step 1: Write failing selftest asserts** (`selftest_paths`)

```python
out = status_text(board_with_card("QA", "T"), width=120)
assert "In flight: 1/1 (QA)" in out and "REVIEW 0" in out and "QA 1" in out and "DOING 0" in out
assert "In flight: 0/1" in status_text(Board.parse(SKELETON), width=120)
assert json_status(board_with_card("Ready for review", "T"))["column"] == "Ready for review"
assert pane_data(board_with_card("QA", "T"))["column"] == "QA"
assert max(len(l) for l in status_text(board_with_card("QA", "T"), width=80).split("\n")) <= 80
# pause after current card holds while card is in QA; message names the column
# lead lock held across a move (lock file unchanged by move_card)
# approval to Blocked from each of the three columns -> card only in Blocked; approve -> top of Backlog, Phase kept
# metrics: cycle time of a card Doing->Shipped unchanged; Doing->QA->Doing->Shipped counts one span
# old strings ("in Doing", "DOING %d/1") asserts rewritten to "in flight (Doing, Ready for review or QA)"
```

- [ ] **Step 2: Run selftest.** Expected: FAIL.
- [ ] **Step 3: Implement** per the spec table: replace each `.doing` use whose text means in flight with the column-naming message; status columns `DOING, REVIEW, QA, BACKLOG, BLOCKED, SHIPPED` wrapping (not truncating) to the terminal width; add `METRICS_COLS` names. After the change grep `\bdoing\b`, `"Doing"` in board.py and justify leftovers in the commit body.
- [ ] **Step 4: Run selftest.** Expected: `board.py: selftest passed`.
- [ ] **Step 5: Commit** `board: status, pane, metrics and approval know the in-flight columns`

### Task 4: Web board: columns, drag guards, server guards, css

**Files:**
- Modify: `skills/kanban/board.py` web guards (:2687-2698, :2845 `board_cards`, :2881, :3280, :3321); `skills/kanban/web/board.html` (:41-46), `board.js` (`renderNow` :384, drag :724-789 and :887, `COLNAME` :942, scan :1002, pane :1049 and :1118), `app.css` (:206-231); selftest

**Interfaces:**
- Consumes: `Board.inflight()`, `remove_card_any` (Task 3).
- Produces: sections `col-review` and `col-qa` in board.html (same markup as Doing, headings "Ready for review" and "QA", count badge); `board_cards` lists the two new sections as read-only; server answers 409 with the Doing message for edit/remove/hold/reorder/move of a card in either; web start refuses when any in-flight section holds a card.

- [ ] **Step 1: Write failing selftest asserts** (`selftest_web`; call handlers directly, never `serve`)

```python
html = read("skills/kanban/web/board.html")
assert 'id="col-review"' in html and 'id="col-qa"' in html
for sec in ("Ready for review", "QA"):
    assert handle_edit(board_with_card(sec, "T"), "T").status == 409
    assert handle_remove(...).status == 409 and handle_move(...).status == 409
    assert web_start_refusal(board_with_card(sec, "T"))
assert board_cards(old_board)["QA"] == []
```

- [ ] **Step 2: Run selftest.** Expected: FAIL.
- [ ] **Step 3: Implement** server guards and html; in board.js generalise Doing handling to a `INFLIGHT_COLS` list (render, drop-refuse, `COLNAME`); css: three in-flight columns `flex: 1`, stack below the current breakpoint, empty columns keep the dashed placeholder.
- [ ] **Step 4: Run** `python3 skills/kanban/board.py selftest` (passed) and `node --check skills/kanban/web/*.js` (no output).
- [ ] **Step 5: Commit** `web: Ready for review and QA columns, read-only for the user`

### Task 5: register.tsx pane and band

**Files:**
- Modify: `hooks/register.tsx` (:11, :105, :133-134, :226-234), `hooks/register.test.tsx` (if present; else the nearest `hooks/*.test.tsx`)

**Interfaces:**
- Consumes: `pane_data` key `column` (Task 3).
- Produces: pane label is the column name of the in-flight card (fallback "Doing" when `column` is absent); band text `<title> (QA)`.

- [ ] **Step 1: Write failing test** in the existing test file: pane data `{column: "QA", title: "T"}` renders a label containing `QA` and band `T (QA)`; data without `column` renders as today.
- [ ] **Step 2: Run `claude plugin test .`.** Expected: FAIL.
- [ ] **Step 3: Implement** in register.tsx, reading `column` with the Doing fallback.
- [ ] **Step 4: Run `claude plugin test .` and `claude plugin validate .`.** Expected: pass.
- [ ] **Step 5: Commit** `hooks: pane and band show the in-flight column`

### Task 6: SKILL.md and the four flows

**Files:**
- Modify: `skills/kanban/SKILL.md` (:23, :45, :70-77, :131), `skills/kanban/flows/superpowers.md` (role table :57-60), and the speckit, bmad and plain flow files; selftest only if a test reads this wording

**Interfaces:**
- Consumes: CLI `board.py move <slug> <doing|review|qa>` (Task 2).
- Produces: wording only, per the spec "When the lead moves the card" steps 1-4.

- [ ] **Step 1: Write failing check** in selftest: each flow file and SKILL.md contains `board.py move` and none contains "one card in Doing, ever" or "still in Doing".
- [ ] **Step 2: Run selftest.** Expected: FAIL.
- [ ] **Step 3: Edit the docs**: three-column rule replaces "one card in Doing, ever"; resume list `Doing:`, `Ready for review:`, `QA:` all mean "resume at its Phase"; ":23" test reads "no card in flight"; each flow: after build and green step tests, `move review` (Phase review, review and final_review roles work it); after the fix wave, `move qa` (Phase qa, tests role plus verification) before the post-review tests run; green continues to ship from QA; a finding or red run `move doing` and Phase back to the build step. Role table gains a "runs in column" note.
- [ ] **Step 4: Run selftest, then `claude plugin validate .`.** Expected: pass; then grep `\bDoing\b` across SKILL.md and flows and justify leftovers.
- [ ] **Step 5: Commit** `docs: kanban skill and flows use Ready for review and QA`

---

## Self-review

- Coverage: file format, old files, accessor (T1); move, builder-check items 1-3, 5 (T2); status, pane_data, metrics, table paths, wording item 4 (T3); web (T4); band (T5); SKILL/flows (T6). Spec test 10 (archived story and old fixture run `status`) is covered inside T3's `old` fixture asserts; add an archived-story `status` call there.
- Names consistent: `inflight`, `inflight_all`, `INFLIGHT`, `move_card`, `remove_card_any`, `column` key.
- Proportion: bodies left to the implementer; asserts carry the spec's exact strings.
