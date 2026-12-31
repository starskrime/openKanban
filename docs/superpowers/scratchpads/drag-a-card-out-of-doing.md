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
7 Review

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
Review the branch diff (4f94025..72f6109).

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
none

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
