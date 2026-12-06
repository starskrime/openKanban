# Scratchpad: Parallel ship on an unclean main, and pausing read as paused

## Card
user: "yes add both (ship refuses on a main left unclean by another card's scratchpad or a web Configuration save; card agents read Board: pausing as paused)" Asked 2026-12-05. Size: ?. Spec and plan: none yet.

## Prompt
Fix two problems seen on 2026-12-05 and 06: (1) board.py ship refuses with main must be checked out and clean when the only uncommitted changes on main are another in-flight card's scratchpad (written on disk between checkpoints) or the user's web Configuration save to .claude/kanban.json; ship should commit or set aside just those known paths safely, never touching any other uncommitted change, so a parallel ship goes through; (2) a card agent read Board: pausing as paused and stopped mid-build; make pausing unambiguous (one line in skills/card-lead/SKILL.md and, if the gate or hook text misleads, in that text) so a card in flight finishes on a pausing board and only paused or a gate refusal stops it; done when a test ship with another card's dirty scratchpad and a dirty kanban.json succeeds without losing either change, and the card-lead rules say pausing means finish this card.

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
Size the card (step 3).

## Decisions
none

## Open findings
none

## Tests
none

## External state
none

## Notes
- Seen 2026-12-05: ship of Web board: a card in Doing refused (main must be checked out and clean) with .claude/kanban.json (user's web Configuration save) and the Detect stuck card agents scratchpad uncommitted on main; the Lead committed both by hand (53ecd68).
- Seen 2026-12-05: the Detect stuck card agents card agent read Board: pausing (after in-flight cards, incl. itself) as paused, saved a wip commit and stopped mid-build although board.py gate said Go on; its retro logged it as a lesson candidate. Find what text misled it (card-lead SKILL.md, the hook or gate text, ref § Pause now).
- Ship code: skills/kanban/kanban/ship.py (_ship clean-main check); v0.53.0 added _shipped_entry and pushing main.
- The user started this card from the CLI ask on 2026-12-06.

## Release
none

## Ledger
none
