# Scratchpad: Drag a card out of Doing

## Card
user: "i do not have drag option on doing card to move to backlog or blocked" (asked 2026-12-31). Size: ?. Spec and plan: none yet.

## Prompt
On the web board let the user drag a card in Doing to Backlog or Blocked, and do the same from its More menu for keyboard users. Today only Claude moves cards in flight. The move must stop the agent working on the card, keep its branch, worktree and unsaved files, and not let the run pick the card again by itself until the user releases it.

## Branch
none

## Worktree
none

## Head
none

## Step
3 Size

## Steps
none

## Done
- [ ] size
- [ ] build
- [ ] review
- [ ] tests
- [ ] ship

## In flight
none

## Next action
Read the drag code in web/board.js (dropTarget, dropOn, DRAG_MSG), move_card in cards.py, /api/move in web.py, the hook checks for a card that left flight, and the web events the Lead gets; then size the card.

## Decisions
- my call (lead): Ready for review and QA get the same way out as Doing — why: they are the same card in flight, and a user who wants it back cannot know which of the three it is in
- my call (lead): a card dragged to the Backlog is put on HOLD as taken out by the user — why: a running board would otherwise pick it again at once
- my call (lead): a card whose ship is running cannot be dragged; the board says why — why: a half-done merge, tag or push
- my call (lead): only the user drags it out; dragging INTO Doing, Ready for review, QA or Shipped stays refused — why: not asked, and the gates are there

## Open findings
none

## Tests
none

## External state
none

## Notes
none

## Release
none

## Ledger
none
