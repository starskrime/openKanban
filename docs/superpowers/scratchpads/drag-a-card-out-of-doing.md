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
5b8393d (rebased on 4bdfe3d; the build commit is now 7bd9551, before the rebase 72f6109)

## Plan
1. `move_card` (cards.py): the in-flight columns are a source when the web names them; refused before the lock while that card's ship runs; Backlog adds `HOLD: taken out by the user.`, Blocked the reason; Branch from the scratchpad; the claim is dropped; the event tells the Lead to stop the agent and pick on.
2. limits.py and hooks.py: an agent whose worked-on card is in Backlog or Blocked only saves; a new dispatch for it is refused.
3. web.py marks the card that ships; board.js: handle, More menu (To Backlog, Block), drop targets, texts.
4. SKILL.md web events, card.md save rule, README.md.
5. One browser script on a throwaway project, one picture.

## Step
8 QA: done; ready to ship, waits for the lead's check of the fixes

## Steps
none

## Done
- [x] size
- [x] build
- [x] review
- [x] fixes — 5b8393d
- [x] tests
- [ ] ship

## In flight
none

## Next action
Wait for the lead's message to go on. Then `board.py ship drag-a-card-out-of-doing` in its own call, check main, origin and the tag, `board.py cleanup`.

## Decisions
- my call (lead): Ready for review and QA get the same way out as Doing — why: they are the same card in flight, and a user who wants it back cannot know which of the three it is in
- my call (lead): a card dragged to the Backlog is put on HOLD as taken out by the user — why: a running board would otherwise pick it again at once
- my call (lead): a card whose ship is running cannot be dragged; the board says why — why: a half-done merge, tag or push
- my call (lead): only the user drags it out; dragging INTO Doing, Ready for review, QA or Shipped stays refused — why: not asked, and the gates are there

- my call: a run's `cards left` is not given back for a card the user took out — why: a web Start of one card has a budget of 1, and giving it back would start a card nobody asked for
- my call: the touch drag fix is in this card — why: the brief asks for touch, and on main a touch drag of any card did nothing (lost capture of the handle bubbled and ended the drag)
- my call: the event says the agent stops by itself, not "TaskStop it" — why: killing it at once could cut off its save
- my call: the stop applies to any card with a scratchpad that sits in Backlog or Blocked, not only a dragged one — why: no marker to keep in step, and such a card has no work going on in any case

- my call: a QA card whose branch has no commit of its own also counts as merged and cannot be dragged out — why: git cannot tell the two apart cheaply, and it is rare
- my call: a drop to Backlog uses the card's present column only when the old and the new one are both in flight — why: reordering a Backlog card must never take a card out that was just picked

## Open findings
- Both reviews' findings are fixed in 5b8393d, each server and hook one with a test that was red first: a ship of any card refuses the move at once; the taken-out agent cannot merge or push; an unnamed agent stays bound to its card through the next pick, and no slot is given back; a QA card already merged into main stays; drag of a card in flight only by the handle; longer toast with To top and Start; the form keeps the typed reason; SKILL.md and card.md texts.
- Known limit (as for every web move): while backlog.md has uncommitted changes the board answers "Commit or wait, then try again". It happened once in the live run, in the seconds before the agent committed its sizing.

## Tests
5b8393d (rebased): `python3 skills/kanban/board.py selftest web limits moves git parallel locks watch board ship`: "board.py: selftest passed (board git limits locks moves parallel ship watch web)". Full suite: not run, release.sh runs it once.
Browser (Chromium, throwaway project, one script, 23 s, no page errors): Doing by the handle to Backlog on HOLD; QA by the handle to Blocked with a reason; dragging the tile's text selects text and moves nothing; keyboard More > Block on a Doing card; while another card ships the drag and the form say so, the card stays in Doing and the typed reason is kept.
Live (haiku, throwaway project, plugin copy of the pre-rebase 9dd0cdb, same diff): the card was taken out by POST /api/move while its agent had an unsaved test file. The agent's next test run was refused; it committed the wip, committed the scratchpad and ended "Out of flight" within 28 s. No merge, no push, branch, worktree and file kept; the run said "Nothing to pick". After POST /api/hold release, pick said `Resume: "Count lines and more" (Phase: build)`; the new agent went on from the wip commit and shipped the card.

## External state
none

## Notes
Early picture: /private/tmp/claude-501/s/432044921526/scratchpad/drag-doing.png
Not proven: a pen (same pointer code as touch); a live agent that is told to stop in Ready for review or QA (live run was in Doing; hook tests cover the rest); a live agent trying to merge or push after the move (it did not try; hook test only).

## Evidence

- Tests: `python3 skills/kanban/board.py selftest web limits moves git parallel locks watch board ship` -> board.py: selftest passed (board git limits locks moves parallel ship watch web) (on 5b8393d)
- Diff: 13 files changed, 246 insertions(+), 50 deletions(-)
- Commits: 5b8393d Take a card out: refuse during any ship and after a merge, no push from its agent, drag by the handle only; 7bd9551 Drag a card out of Doing, Ready for review or QA, to Backlog or Blocked
- Open findings: - Both reviews' findings are fixed in 5b8393d, each server and hook one with a test that was red first: a ship of any card refuses the move at once; the taken-out agent cannot merge or push; an unnamed agent stays bound to its card through the next pick, and no slot is given back; a QA card already merged into main stays; drag of a card in flight only by the handle; longer toast with To top and Start; the form keeps the typed reason; SKILL.md and card.md texts. - Known limit (as for every web move): while backlog.md has uncommitted changes the board answers "Commit or wait, then try again". It happened once in the live run, in the seconds before the agent committed its sizing.
- Note: branch not rebased on main
- [x] a card in Doing, Ready for review or QA goes to Backlog or Blocked by drag or from its More menu — in Chromium: Doing to Backlog and QA to Blocked by the handle after the fixes, Ready for review to Blocked and touch Doing to Blocked before them; keyboard More menu: To Backlog and Block on a Doing card; dragging the tile's text moved nothing
- [x] its agent is told to save and stop, nothing is deleted, and the run does not pick it again until the user releases or unblocks it — live haiku run: taken out by /api/move, the agent's next test run was refused, it committed its work and stopped in 28 s, origin unchanged, branch and worktree kept, run said Nothing to pick; after the release pick said Resume (Phase: build) and a new agent went on from that commit
- [x] a card whose ship runs stays put and the board says why — in Chromium with a ship marked live: the shipping card had no handle; dragging another card out of Doing answered "Login speed" is shipping; take this card out when that is done, and it stayed in Doing

## Retro

- Slowed us: Two reviews found that a ship of another card blocked the move for up to 30 minutes and that a taken-out agent could still merge; both fixed with a red test first. A live haiku run showed the agent save, stop and resume.
- Fix waves: 0
- Open findings at ship: - Both reviews' findings are fixed in 5b8393d, each server and hook one with a test that was red first: a ship of any card refuses the move at once; the taken-out agent cannot merge or push; an unnamed agent stays bound to its card through the next pick, and no slot is given back; a QA card already merged into main stays; drag of a card in flight only by the handle; longer toast with To top and Start; the form keeps the typed reason; SKILL.md and card.md texts. - Known limit (as for every web move): while backlog.md has uncommitted changes the board answers "Commit or wait, then try again". It happened once in the live run, in the seconds before the agent committed its sizing.
Lesson candidate: A live test script that acts on the board retries when the board answers try again, since an agent may be changing backlog.md at that moment.

## Release
- On the web board you can drag a card out of Doing, Ready for review or QA by its handle, to Backlog or Blocked. The same is in the card's More menu for the keyboard: "To Backlog" and "Block…".
- The agent working on the card saves its work and stops at its next step. It can no longer merge or push. The branch, the worktree and the files stay.
- In Backlog the card is on HOLD as taken out by you, so the run does not pick it again by itself. In Blocked it waits with the reason you type.
- To bring it back: Respond, then "Release to build", then "To top" or Start (from Blocked: Unblock). Claude goes on from the same branch and phase.
- While any card is shipping, cards in flight stay where they are and the board says which one is shipping. A card whose branch is already merged also stays: finish its ship.
- Fixed: dragging a card by touch did nothing; it works now.
- Known limit: if Claude has the board file open for a change at that moment, the board asks you to try again.

## Ledger
none
