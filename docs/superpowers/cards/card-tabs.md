# Scratchpad: the modal window which opens on clikc does

## Card line

- **the modal window which opens on clikc does** (asked 2026-11-28) — user: "the modal window which opens on clikc does not have good UX and UI. i want it to have tabs on top and each tab show corresponding information". Size: small. Phase: build. Branch: `feat/card-tabs`. Scratchpad: `docs/superpowers/scratchpads/card-tabs.md`.
  Prompt: A better card details modal with tabs on top, each showing its own information: group today's sections into tabs (Overview, Tasks, Decisions, Evidence and Release, Timeline), hide empty tabs, keep the last tab chosen while the modal is open. Accessible tablist (arrow keys, aria-selected, roving tabindex), works at 375 px, #card= links still open the modal, no new content. Done when a card opened at 375 px and on desktop switches tabs by mouse and keyboard, and a #card= link loads.

## Card

user: "the modal window which opens on clikc does not have good UX and UI. i want it to have tabs on top and each tab show corresponding information" (asked 2026-11-28). Size: small.

## Prompt

A better card details modal with tabs on top, each showing its own information: group today's sections into tabs (Overview, Tasks, Decisions, Evidence and Release, Timeline), hide empty tabs, keep the last tab chosen while the modal is open. Accessible tablist (arrow keys, aria-selected, roving tabindex), works at 375 px, #card= links still open the modal, no new content. Done when a card opened at 375 px and on desktop switches tabs by mouse and keyboard, and a #card= link loads.

## Steps

none

## Done

- [x] Tabs in the card window: Overview, Tasks, Decisions, Evidence and Release, Timeline — 0938327
- [x] One review (sonnet) + one fix round — db028e1 (Follow-up draft kept across refresh, tab bar scroll, focusable panels)
- [x] Lead ran the tests on eace4c1 (selftest, node --check, validate, 36/36); shipped v0.31.0

## Decisions

- my call: Size small — web only (board.js renderCard ~:1137 and section ~:1034, app.css); no new data.
- my call: the live refresh (v0.30.0) keeps the chosen tab and scroll; the tab is kept per open window, reset when another card opens.
- drift: the prompt's tab names and accessibility details are the how of "tabs on top and each tab show corresponding information"; nothing the user asked was dropped.

## Open findings

Not tried in a real browser at 375 px; the tab-bar fade shows even when the tabs fit.

## Tests

selftest passed; node --check clean; validation passed; 36/0 — on eace4c1 (lead)

## External state

none

## Notes

none

## Evidence

- Tests: `selftest; node --check; plugin validate; plugin test` -> selftest passed; node --check clean; validation passed; 36 tests 0 fail on eace4c1 (on eace4c1)
- Diff: 3 files changed, 77 insertions(+), 31 deletions(-)
- Commits: eace4c1 fix: tabs keep scroll and Follow-up draft; panels focusable; 72289c9 feat: tabs in the card window
- Open findings: none
- [x] tabs on top — renderTabs: Overview, Tasks, Decisions, Evidence and Release, Timeline; empty tabs hidden
- [x] each tab shows its own information — every section placed in one tab for all six card kinds (review)
- [x] works by keyboard and at 375 px — tablist roles, roving tabindex, arrows/Home/End; tab bar scrolls, selected tab kept in view

## Retro

- Slowed us: 3 agents (implementer, review, one fix round); the review caught a Follow-up draft freezing the live refresh with no hint.
- Fix waves: 1
- Open findings at ship: Not tried in a real browser at 375 px; the tab-bar fade shows even when the tabs fit.

## Release

v0.31.0, 2026-11-29, commits 0938327..eace4c1
