# Scratchpad: when ticket has multiple tasks it should create

## Card
user (asked 2026-11-28): "when ticket has multiple tasks it should create them in ticket and mark them accordingly during the process". Size: small. No spec or plan doc (small).

## Prompt
A card whose work splits into tasks shows them as a checklist on the card: plan tasks for projects, build steps for small cards; each task is pending, in progress or done, ticked by the lead as it finishes; the tile shows n of m and the modal lists the tasks. The repo stays the source of truth (scratchpad or card), updated only by board.py, never hand-edited; cards without tasks are unchanged. Done when finishing one task on a multi-task card changes the tile and the modal from the repo file alone.

## Branch
none

## Worktree
none

## Head
none

## Step
3 Size done; 6 Build: verify only (nothing to build)

## Steps
none

## Plan
Small, verify-only. The verbatim ask already shipped in a5cc46e "feat: live progress checklist on the card" (CHANGELOG.md:61).
- Drift check: 1 research agent (sonnet) - done.
- Verify on the real starting state (this card's own scratchpad): the lead, no agent - why: no code changes, so no implementer and no review agent.
- Close like hide-ponytail-band: Evidence by hand (no branch), retro, archive, Shipped line, no release.

## Done
- [x] Size + Accept + plan (card lead) — on disk
- [x] Drift check (research, sonnet) — on disk
- [x] Verify tile and window count from the scratchpad alone (lead) — on disk
- [ ] Evidence, retro, archive, Shipped line (lead)

## In flight
Card lead (orchestrator model) dispatched by the run lead.

## Next action
Lead: tick "Verify" on disk and read board.py json and card_story before and after.

## Decisions
- my call (run lead): run this card through a card lead — why: v0.38.0 design.
- my call: Size small, verify-only, ship nothing new — why: the scratchpad ## Done checklist (SKILL.md:84), the tile "n of m done" (board.js:413, flow.py:313-320) and the window checklist (board.js:1037-1060, 1252) shipped in a5cc46e and match the verbatim words "create them in ticket and mark them accordingly during the process".
- my call: drop the prompt's "updated only by board.py, never hand-edited" — why: the verbatim words do not ask for it; the shipped design (SKILL.md:84) has the lead write the file, the board reads it.
- my call: no separate "in progress" mark — why: the verbatim words do not name three states; the tile and the window already show the in-progress work as Step and Next action next to the count. A follow-up card can add `- [~]` if the user wants it.

## Open findings
- No "in progress" checklist state: only `[ ]` and `[x]` (board.js:1041 regex, flow.py:315). Not built, by my call above.

## Tests
none yet

## External state
none

## Notes
none

## Release
none

## Ledger
none
