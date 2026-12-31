# Scratchpad: Drag a card out of Doing

## Card
user: "i do not have drag option on doing card to move to backlog or blocked" (asked 2026-12-31). Size: small. Spec and plan: none (small); see ## Plan.

## Prompt
On the web board let the user drag a card in Doing to Backlog or Blocked, and do the same from its More menu for keyboard users. Today only Claude moves cards in flight. The move must stop the agent working on the card, keep its branch, worktree and unsaved files, and not let the run pick the card again by itself until the user releases it.

## Branch
feat/drag-a-card-out-of-doing

## Worktree
.claude/worktrees/drag-a-card-out-of-doing

## Head
72f6109

## Plan
1. `move_card` (cards.py): the in-flight columns are a source when the web names them; refused before the lock while that card's ship runs; Backlog adds `HOLD: taken out by the user.`, Blocked the reason; Branch from the scratchpad; the claim is dropped; the event tells the Lead to stop the agent and pick on.
2. limits.py and hooks.py: an agent whose worked-on card is in Backlog or Blocked only saves; a new dispatch for it is refused.
3. web.py marks the card that ships; board.js: handle, More menu (To Backlog, Block), drop targets, texts.
4. SKILL.md web events, card.md save rule, README.md.
5. One browser script on a throwaway project, one picture.

## Step

7 Review: report in

## Steps
none

## Done
- [x] size
- [x] build
- [ ] review
- [ ] tests
- [ ] ship

## In flight
none

## Next action

Fix the findings that are real, in one round; then QA and ship.

## Decisions
- my call (lead): Ready for review and QA get the same way out as Doing — why: they are the same card in flight, and a user who wants it back cannot know which of the three it is in
- my call (lead): a card dragged to the Backlog is put on HOLD as taken out by the user — why: a running board would otherwise pick it again at once
- my call (lead): a card whose ship is running cannot be dragged; the board says why — why: a half-done merge, tag or push
- my call (lead): only the user drags it out; dragging INTO Doing, Ready for review, QA or Shipped stays refused — why: not asked, and the gates are there

- my call: a run's `cards left` is not given back for a card the user took out — why: a web Start of one card has a budget of 1, and giving it back would start a card nobody asked for
- my call: the touch drag fix is in this card — why: the brief asks for touch, and on main a touch drag of any card did nothing (lost capture of the handle bubbled and ended the drag)
- my call: the event says the agent stops by itself, not "TaskStop it" — why: killing it at once could cut off its save
- my call: the stop applies to any card with a scratchpad that sits in Backlog or Blocked, not only a dragged one — why: no marker to keep in step, and such a card has no work going on in any case

## Open findings

- Paths are under `/Users/bakirtalibov/Desktop/claude-kanban/.claude/worktrees/drag-a-card-out-of-doing/skills/kanban/`. I read the code only and ran nothing.
- 1. **Before ship** - `kanban/cards.py:313`: only the shipping card itself is refused. `ship()` (`kanban/ship.py:328`) holds the board lock for the whole ship, so with `parallel` > 1, dragging card B while A ships leaves the request waiting (limit 30 min). The next redraw shows B back in Doing with no message, and its agent works on. `tests/test_limits.py:318` misses this because it takes only `ship_lock`. Fix: for an in-flight `frm`, answer 409 at once when any title is shipping ("<A> is shipping; take this card out when that is done"), and change that test line.
- 2. **Can wait** - `web/board.js:1049`: a mouse drag from anywhere on a Doing tile now starts a move, so selecting its "Next action" text no longer works. A slip into the adjacent Backlog stops the agent without a question. Release is the way back. Fix: for in-flight tiles, start only from the handle (`|| inflightCol(tile.dataset.from)`).
- 3. **Can wait** - `web/board.js:453`: the toast says "To go on: Respond, then Release to build". `_pick` takes the Backlog in order, so the released card waits at the bottom behind every ready card, and a paused board also needs Start. Fix: add "then To top or Start".
- 4. **Can wait** - `web/board.js:51`: that toast, about 25 words, disappears after 4 s. Fix: `Math.max(4000, msg.length * 60)`.
- 5. **Can wait** - `web/board.js:1022` and `:801`: if Claude moves the card during the drag or while the reason form is open, the user gets "The board changed; try again." and the typed reason is lost. Fix: pass `live.dataset.from`, and remove the form only on success.
- No problem found: refresh during a drag or open menu, a ship starting before the drop (409 with the reason), cancelling the reason form, touch fix (scrolling is blocked only on the handle), menu focus and labels, phone layout, old Backlog/Blocked moves, escaping (`textContent` only), README.
- Unproven in a browser: dragging out of QA (the server test covers QA to Backlog), keyboard "Block…" on a Doing card, pen. A live agent stopping is shown by hook tests only.
- Verdict: fix 1, then ship; 2-5 can follow, 2 first.**
- Not checked in depth: the agent-stop hooks in `limits.py`, outside my part.
- Paths are under `/Users/bakirtalibov/Desktop/claude-kanban/.claude/worktrees/drag-a-card-out-of-doing/skills/kanban/`. I read the code and ran nothing.
- 1. **Before ship**, `kanban/limits.py:352`: a taken-out card can still be merged or pushed. `_only_saves` passes every git command, and the hook checks `release_match` only on a paused board, so `git merge feat/x` or `git push origin main` goes through (`board.py ship` does refuse). Fix: there, also refuse when `release_match(root, command)` is true, change "git … still pass" to "git (not push or merge)", and test it.
- 2. **Before ship**, `kanban/flow.py:206-210`: at `parallel: 1`, a card agent dispatched without `card:<slug>` is not stopped once the next card is picked. `_pick` calls `forget` on the held card, which deletes the agent's binding. `_agent` then ties it to the new card in flight, so it works on and its tokens count against that card. Named agents are safe. The same loop can also give a `--cards` slot back for a dragged card at its last limit stop, against the lead's decision. Fix: start the held branch with `if hold_reason(c) == "taken out by the user": continue` (release already forgets), and test an unnamed agent through a pick.
- 3. **Can wait**, `SKILL.md:17`: once the card is picked again, a still-living old agent is allowed to work beside the new one. Only this text prevents that, and it covers "releases", not Unblock. Fix: say "releases or unblocks it".
- 4. **Can wait**, `kanban/cards.py:313`: a ship that failed after its merge leaves no live marker, so the card can be dragged out half-shipped. Without `release_per: "run"`, other ships then stop at "half-done release". Fix: refuse a QA card whose branch is already in main.
- 5. **Can wait**, `card.md:29`: `board.py verify` checks only in-flight cards on a paused board, so it proves nothing for a taken-out card. Fix: for this case ask for a clean `git status` in the worktree and on the scratchpad.
- These hold: the ship race (`_ship` and `_move_card` both re-check under the board lock), worktree, branch and scratchpad kept, resume from Branch and Phase, a full board, pausing, and refused re-dispatch.
- Accept: "told to save and stop" fails in case 2 and is shown by hook tests only, with no live agent. The other parts are met in code.
- Not checked: `board.js` beyond the diff, and the ship test group. Limit counts restart at zero after a release, as for any HOLD.
- Verdict: not ready to ship. Fix 1 and 2 with their tests, then ship without a second full review.

## Tests
72f6109: `selftest git web limits parallel locks watch moves board` passed, then `web` again after a toast text change. Not run: ship group and the full suite (release).
Real browser (Chromium, throwaway project): mouse Doing to Backlog, mouse Ready for review to Blocked with a reason, touch Doing to Blocked, keyboard More > To Backlog, drop on QA refused, shipping card has no handle or menu and says why; no page errors.

## External state
none

## Notes
Early picture: /private/tmp/claude-501/s/432044921526/scratchpad/drag-doing.png
Not proven: a pen (same pointer code as touch); a live agent stopped by a drag (shown by hook tests only); keyboard Block from More on a Doing card in a browser.

## Release
none

## Ledger
none
