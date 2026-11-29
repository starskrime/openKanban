# QA and Ready for review columns

Date: 2026-11-29. Card: "i do not see QA and ready for review columns in kanban board where already existing agents will pick and work". Size: project. Every "my call" is an assumption the builder may challenge with evidence.

## Intent and why
The board shows Backlog, Doing, Blocked and Shipped. A card in Doing may be building, in final review or in the full test run, and the user cannot see which. The user wants two more columns, Ready for review and QA, where the agents that already exist (the `review` and `final_review` roles, and the `tests` role) pick the card up and work it. The columns must be real places the card sits in backlog.md, so the board, the web page and a fresh session after `/clear` all agree.

## Goals
- A card visibly passes Doing, Ready for review, QA, Shipped; a finding or a red run sends it back to Doing.
- The matching role works the card in its column (review and final_review in Ready for review; tests in QA).
- WIP stays 1, counted across Doing, Ready for review and QA together.
- Terminal status, web board, pane/band, metrics and SKILL.md/flows all show and describe the new columns.
- Blocked, pause, stop, approval, follow-up and archive keep working from any in-flight column.

## Non-goals
- No parallel N (a later card in Backlog). No new agent roles. No per-column WIP above 1.
- No change to what review or tests do, only where the card sits while they do it.

## Anti-goals
- Breaking an old backlog.md or an archived story (docs/superpowers/cards/*.md).
- The lead losing the card after compaction: the section the card sits in plus its `Phase` must be enough to resume.
- A card in two sections at once, or a move that half-completes.

## Constraints
- Stdlib Python only (skills/kanban/board.py); web page obeys the CSP and writes with `textContent`, never `innerHTML` for card text.
- backlog.md is the source of truth. The `Board:` line is never hand-edited (board.py writes it).
- One commit per backlog.md write, as today.

## Approaches
(a) Real sections `## Ready for review` and `## QA` in backlog.md. Chosen (my call). The user asked for columns where agents "pick and work", which needs the card to really be there, survive `/clear`, and be readable by every existing parser. The later parallel-N card needs real sections too. Cost: the Doing assumption appears in about 40 places (Notes map below).
(b) Columns derived from the card's `Phase`. Dropped (my call): the card never leaves Doing, so the lead lock, the roles and any later per-column limit still see one column, and the user's complaint ("I do not see the columns") would be answered with a display trick that disagrees with the file.

## Design

### File format
SKELETON (board.py:118) becomes Doing, Ready for review, QA, Backlog, Blocked, Shipped, in that order (my call: in-flight columns together, left of Backlog's neighbours as today's Doing sits). Section names are exactly `## Ready for review` and `## QA`. Card lines are unchanged; only the section differs.

### Old files (my call)
`Board.cards()` (board.py:373) raises on a missing section today. For the two new names it returns `[]` instead; every other name still raises. Nothing rewrites an old file to add the sections. `board.py move` inserts a missing section on first use, right after the previous in-flight section (or after `## Doing`), in the same commit as the move. Status and web show the columns empty when absent. `board.py init` never overwrites, as today.

### In-flight accessor (my call)
Add `INFLIGHT = ("Doing", "Ready for review", "QA")` and `Board.inflight()` returning `(card, column)` or `(None, "")`. `Board.doing` stays and returns the card from `inflight()`, so the ~40 callers keep working and are then audited one by one (table below). If two in-flight sections hold cards (hand edit, merge), `doing` returns the first in INFLIGHT order and `status`/`gate` print a warning line "more than one card in flight"; nothing is auto-repaired.

### `board.py move <slug> <column>` (my call on the name)
Columns accepted: `doing`, `review`, `qa`. Guards, each a BoardError with a one-line reason and exit 1:
- The slug must be the in-flight card (title slug as `card_slug` computes it); a Backlog, Blocked or Shipped card is refused.
- Only these transitions: Doing to Ready for review; Ready for review to QA; Ready for review to Doing (review findings); QA to Doing (red run or finding). Same-column and any other pair are refused.
- Refused while the board is paused or stopping (`stop_reason()`), except a card already in flight may still move back to Doing so the lead can finish it (my call).
- The move is one write: remove the card block from the source, insert it at the top of the target (creating the section if missing), keep every field (`Phase`, Branch, Spec, Plan, Scratchpad, strike-through) untouched, commit backlog.md alone with message `board: "<title>" to <column>`.
Shipping stays the existing path (approval gates, then merge, then the existing Shipped write); it is allowed only when the card is in QA (my call: a card cannot ship without having been through QA). `archive` is unchanged apart from the wording in "still in flight" errors, which now name the column.
`board.py status --json` and `board.py gate` report the column (`"column": "QA"`) next to the card.

### When the lead moves the card, and who works it (my call)
In every flow (superpowers, speckit, bmad, plain) the Review step is the boundary:
1. Build finished, all steps' own tests green: `board.py move <slug> review`, Phase: review. The `review` role (per-task review) and the `final_review` role work the card here: whole-branch review, one fix wave, one scoped check.
2. Fixes done: `board.py move <slug> qa`, Phase: qa. The `tests` role does the full run, then verification-before-completion (superpowers) or the flow's equivalent.
3. Green: continue to Ship (gates, merge, release) with the card still in QA until the existing ship write.
4. A finding the fix wave cannot close, or a red QA run: `board.py move <slug> doing`, Phase back to the build step, fix, and go forward again. Review limits (one review, one fix round) are unchanged.
SKILL.md: replace "one card in Doing, ever" with the three-column rule; resume rules (SKILL.md:70-77) read the in-flight column, so `Doing:`, `Ready for review:` and `QA:` lines in the resume list all mean "resume at its Phase"; the "go to step 2 if Doing is empty" test (SKILL.md:23) means "no card in flight". Each flow's "With nothing in Doing" and "still in Doing" wording becomes "in flight". The role table in superpowers.md:57-60 gains a column-where-it-runs note.

### Terminal status (board.py:505-530)
Columns: `DOING n`, `REVIEW n`, `QA n`, `BACKLOG n`, `BLOCKED n`, `SHIPPED`. The WIP text `DOING %d/1` becomes one line under the table: `In flight: 1/1 (QA)` or `In flight: 0/1`. Scratchpad line and skipped/adopted counts use the in-flight card. Table width: COLUMN may need to shrink so six columns fit 120 chars (my call: wrap rather than truncate).

### Web board
- board.html (:41-46): two new `<section>`s with the same markup as Doing, ids `col-review` and `col-qa`, heading text "Ready for review" and "QA", count badge.
- board.js: `renderNow` (:384) renders the two lists; `COLNAME` (:942) and the scan (:1002) learn the names; the pane (:1049, :1118) shows the in-flight column name.
- Drag guards (:724-789, :887) and server guards (board.py:2687-2698, :2881): the user cannot drag a card into or out of Ready for review or QA, exactly as for Doing (server answers 409 with the same message). Only the lead moves cards there.
- app.css (:206-231): six columns; widths shrink responsively (my call: the three in-flight columns share the width Doing has today plus Backlog's, flex 1 each; below the current breakpoint they stack as today). Empty in-flight columns keep a dashed placeholder.
- Web start (board.py:3280, :3321): refuses when any in-flight column holds a card (today: Doing).
- CSP unchanged; no new inline script.

### Pane and band (hooks/register.tsx :11, :105, :133-134, :226-234)
The pane's "Doing" label becomes the column name of the in-flight card; the band shows `<title> (QA)`. `pane_data` (board.py:697-715) adds `column`. Update register.test.tsx to match.

### Metrics (METRICS_COLS :2363, cycle time :2480-2506, label :2574)
METRICS_COLS adds the two names so history parsing sees them. Cycle time stays first-in-flight to Shipped: a card entering Doing starts the clock; moves between in-flight columns neither restart nor stop it; the new columns count as in flight (my call). Fix rounds may count QA/Review to Doing moves later; not in this card.

### Every Doing-assuming path (Notes map)
| Path (board.py) | Treatment |
|---|---|
| pause/stop :402, :451, :542-584; `stop_reason` | read `inflight()`; "pauses after <title>" holds while the card is in any in-flight column; message names the column |
| title/recall :601-616; `pad_reason` | use `inflight()`; message "is in <column> without a scratchpad" |
| `pane_data` :697-715 | add `column` (above) |
| lead lock :873, :893, :959, :2331 | lock applies while a card is in any in-flight column; a move does not drop or retake the lock |
| follow-up :1962, :1971 | a follow-up card goes to Backlog as today; "card in flight" checks use `inflight()` |
| approval :3033-3082 | accepts a card in any in-flight column; Blocked write removes it from whichever section holds it; on approve it returns to Backlog top, `Phase` kept, so it re-enters at Doing (my call: re-entry always via Doing, the Phase tells the lead to continue at review or QA step) |
| steps gate :2256 | gate checks the in-flight card whatever its column |
| `board_cards` :2845, edit/remove/hold guards :2687-2698 | the two new sections are listed with Doing as read-only for the user: edit, remove, hold and reorder are refused |
| web start :3280, :3321; archive "while still in flight" | as above; archive refuses a slug found in any in-flight section |
Edit, remove, hold: the lead's own commands that name a card by slug search the three in-flight sections where they search Doing today.

### Tests (selftest, board.py:3525; add in the style of the nearby cases)
1. SKELETON parses with six sections; `cards()` of the two new names is `[]` on an old file lacking them; other missing names still raise.
2. `inflight()` and `doing` return the card and column for each of the three sections; two cards in flight warns.
3. `move`: each legal transition works and commits one file; every illegal pair, a wrong slug, a Backlog card and a paused board are refused with unchanged file bytes.
4. First move on an old file adds the section exactly once; a second move does not duplicate it; no move leaves a card in two sections.
5. Status text and `--json` show the counts, the `In flight: 1/1 (<column>)` line and the column.
6. Pause/stop, lead lock, approval to Blocked from each of the three columns, approve returning to Backlog, archive refusal while in flight.
7. Web: the server refuses start with a card in Ready for review/QA, and 409 on a user edit/move/drag of a card in either new column; the page lists both columns (board.html structure test).
8. Metrics: cycle time unchanged for a card that never used the new columns; a card that did counts one span Doing to Shipped.
9. register.test.tsx: label and band show the column.
10. An archived story and a fixture old backlog.md still load and run `status`.

## Risks
- Missed Doing assumptions: grep `\bdoing\b`, `"Doing"` and `Doing` in board.py, board.js, register.tsx, SKILL.md and flows after the change and justify every remaining hit.
- Six terminal columns are wide; verify at 80 and 120 columns.

## Left to the builder
- Exact command name and flags of `move` (`move`, `to`), and whether `doing`/`review`/`qa` arguments also accept the full column names.
- Column order of the terminal table and exact CSS widths and breakpoint.
- Whether `move` also takes `--phase` to set `Phase` in the same commit (my call: yes would save a write, but not required).
- Exact error wording, commit message wording and the test file split.
- Whether to add the two sections to existing boards on `init`/`update` (my call: no).

## Builder check: settled (2026-11-29)
1. my call: "ship only from QA" is enforced in `board.py archive`: it refuses the in-flight card unless it is in QA ("move it first: board.py move qa"). `evidence` and `approval <slug> ship` do not check the column. The flows say to move to QA before the post-review tests run.
2. my call: the transition table adds Doing -> QA, for a hot fix or a card whose review was skipped, and for a card already in flight when this ships. A card already in Doing at upgrade moves forward with `board.py move` like any other. There is no exemption list. `move` adds a missing section to the file on first use.
3. my call: while the board is `pausing` (pause after the current card), the in-flight card keeps moving forward through ship. While it is `paused` (pause now, or a stopped board), forward moves are refused and a move back to Doing is allowed. Resume clears it.
4. my call: Python checks that read `.doing` keep doing so (Board.doing is the in-flight accessor). User-facing texts that say "in Doing" become "in flight (Doing, Ready for review or QA)" where they mean in flight. Selftests asserting the old strings are updated to the new wording.
5. my call: `move` does not check logged steps. Step order stays the steps gate's job, unchanged.
