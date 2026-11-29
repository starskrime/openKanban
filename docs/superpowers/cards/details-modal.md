# Scratchpad: Card details in a modal window

## Card line

- **Card details in a modal window** (asked 2026-11-28) — user: "And a third one, on click on name, it opens what's inside, but I don't want to open on right side. I want to open like a modal window, like a pop-up, and be everything there, like, you know, very nice, very high UX, high UI. So have these tickets and work on it.". Size: small. Phase: review. Branch: feat/details-modal. Scratchpad: `docs/superpowers/scratchpads/details-modal.md`.
  Prompt: Card details as a modal: clicking a card title opens its details in a centred modal pop-up instead of the right-side panel. Scope: replace the side panel with a modal holding everything the panel shows today, with a very high quality UX and UI: clear layout, readable text, a close button, Escape and click-outside to close. The Edit and Remove buttons do not live inside it (they move onto the card tile, see the card Edit and remove buttons on the card itself). Done when clicking a card title opens a polished modal with all the card details, and the right-side panel is gone.

## Card

user: "And a third one, on click on name, it opens what's inside, but I don't want to open on right side. I want to open like a modal window, like a pop-up, and be everything there, like, you know, very nice, very high UX, high UI. So have these tickets and work on it." (asked 2026-11-28). Size: small (page only). Spec/plan: none.

## Prompt

Card details as a modal: clicking a card title opens its details in a centred modal pop-up instead of the right-side panel. Scope: replace the side panel with a modal holding everything the panel shows today, with a very high quality UX and UI: clear layout, readable text, a close button, Escape and click-outside to close. The Edit and Remove buttons do not live inside it (they move onto the card tile, see the card Edit and remove buttons on the card itself). Done when clicking a card title opens a polished modal with all the card details, and the right-side panel is gone.

## Done

- modal — 0565e63 — why: the user wants details in a centred pop-up, not the right side; native <dialog>, two columns, panel removed; browser check passed (dm-*.png in session scratchpad).
- fix wave — 1340fd8 — why: reviews: drag-select out closed the modal, toast hidden under it, 'none' sections, dead CSS, spacing, CHANGELOG.

## Decisions

- my call: native <dialog> + showModal(): centred, ::backdrop dim, built-in focus containment and Esc; close button; click on the backdrop closes (click target === dialog); `#card=<slug>` still opens it on load and Back closes it (existing history logic); focus returns to the opener tile; body scroll locked while open.
- my call: everything the panel shows moves into the modal (header with title, column, chips; your words; prompt; release + changelog; timeline; plan tasks + done; decisions; open findings; tests; notes; spec/plan paths); a clear, high-quality layout: max width ~ 880 px, max height ~ 85vh with its own scroll, sticky header with close button, two-column body on wide screens (story left: words, prompt, notes, decisions; facts right: chips, release, timeline, tasks), single column under 900 px, full screen under 600 px.
- my call: the right-side panel and its layout classes (layout--open, panel breakpoints from v0.11.0) are removed; columns keep the full width.
- my call: CSP: <dialog> needs no inline script/style; textContent only.
- my call: release v0.14.0.

## Open findings

none

## Tests

Tests passed: selftest, node --check, claude plugin test (12/12) on dfdd277 (rebased).

## External state

v0.13.0 released.

## Notes

- Subagent rules: NEVER pkill/killall; never board.py serve/serve stop from the worktree or main checkout; browser checks only on a throwaway copy with its own git init, killed by pid. No `timeout` binary.

## Release

v0.14.0 (2026-11-28): 0565e63 feat, 1340fd8 fix; rebased tip dfdd277. scripts/release.sh 0.14.0.
