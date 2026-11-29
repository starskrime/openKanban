# Scratchpad: the modal window which opens on clikc does

## Card
user: "the modal window which opens on clikc does not have good UX and UI. i want it to have tabs on top and each tab show corresponding information" (asked 2026-11-28). Size: small.

## Prompt
A better card details modal with tabs on top, each showing its own information: group today's sections into tabs (Overview, Tasks, Decisions, Evidence and Release, Timeline), hide empty tabs, keep the last tab chosen while the modal is open. Accessible tablist (arrow keys, aria-selected, roving tabindex), works at 375 px, #card= links still open the modal, no new content. Done when a card opened at 375 px and on desktop switches tabs by mouse and keyboard, and a #card= link loads.

## Branch
feat/card-tabs

## Worktree
.claude/worktrees/card-tabs

## Head
none

## Step
6 Build

## Steps
none

## Done
- [ ] Tabs in the card window (board.js renderCard ~:1137, app.css)
- [ ] One review (review role)
- [ ] Lead runs the tests, ship

## In flight
implementer (sonnet)

## Next action
On the implementer's report: one review, then the lead runs the tests.

## Decisions
- my call: Size small — web only (board.js renderCard ~:1137 and section ~:1034, app.css); no new data.
- my call: the live refresh (v0.30.0) keeps the chosen tab and scroll; the tab is kept per open window, reset when another card opens.
- drift: the prompt's tab names and accessibility details are the how of "tabs on top and each tab show corresponding information"; nothing the user asked was dropped.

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
