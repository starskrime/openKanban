# Scratchpad: Follow-up ask on a shipped card

## Card line

- **Follow-up ask on a shipped card** (asked 2026-11-28) — user: "we need to have option to open shipped ticket and add follow up ask where agent will use that info do fix bug or add feature". Size: small. Phase: build. Branch: feat/follow-up. Scratchpad: `docs/superpowers/scratchpads/follow-up.md`.
  Prompt: From an opened Shipped card, the user can add a follow-up ask, such as a bug to fix or a feature to add on top of it. The ask becomes work the agent picks up, carrying the shipped card's info (its story, release version and what was done), with the user's follow-up words kept verbatim. The Shipped card stays as history, the new work uses the same card format, and it reaches Claude like other web board changes. Done when opening a Shipped card, adding a follow-up ask, and seeing Claude receive it with that card's info and act on it.

## Card

user: "we need to have option to open shipped ticket and add follow up ask where agent will use that info do fix bug or add feature" (asked 2026-11-28). Size: small (one API, modal section, SKILL lines). Moved to the top of Backlog by the user on the web board.

## Prompt

From an opened Shipped card, the user can add a follow-up ask, such as a bug to fix or a feature to add on top of it. The ask becomes work the agent picks up, carrying the shipped card's info (its story, release version and what was done), with the user's follow-up words kept verbatim. The Shipped card stays as history, the new work uses the same card format, and it reaches Claude like other web board changes. Done when opening a Shipped card, adding a follow-up ask, and seeing Claude receive it with that card's info and act on it.

## Done

- follow-up asks — ef64dbf — why: the user wants to reopen shipped work as a bug fix or feature with its context.
- fix wave — 4deb2df — why: final review: metrics counted text in words; form shown without a story; exact path match; --title with --follow-up refused.

## Decisions

- my call: in the modal of a Shipped card, a Follow up section at the end: a Bug / Feature choice (radio group, default Feature — the user named both; it picks fix/ or feat/ for the branch) and a textarea What should change? (required), Add follow-up / Cancel, inline errors, Ctrl/Cmd+Enter submits; after success a toast "Follow-up added to Backlog" and the modal shows it under Follow-ups. The Shipped card itself is never changed (stays as history).
- my call: POST /api/followup {slug, kind, words} (same API checks) → reuse add_card (v0.18.0: same format, guards, duplicate rules, its own commit) with title `Follow-up: <shipped title>` (numbered ` (2)` when taken) and two server-written fields after `Phase: intake.`: `Follow-up of: \`docs/superpowers/cards/<slug>.md\` (vX.Y.Z).` and `Kind: bug|feature.`; slug must be an archived story that exists; words verbatim as in add_card. Event `added follow-up "<title>" of "<shipped title>"`. Terminal: `board.py add <words> --follow-up <slug> [--kind bug|feature]`.
- my call: SKILL.md + flows: a card with `Follow-up of:` — read that story (and its Evidence/Release) before sizing; Kind bug → branch `fix/<slug>`, feature → `feat/<slug>`; the optimizer gets the story's summary in its context. The web event triggers the optimizer like `added`.
- my call: the modal of a Shipped card lists its follow-ups (cards whose Follow-up of points at its story) with their column; the card API returns them; metrics' reopened count uses the Follow-up of field (exact path match) instead of title text.
- my call: release v0.19.0.

## Open findings

none

## Tests

selftest: followup writes the exact line with both fields; unknown/invalid slug refused; kind validated; numbered title on repeat; words guard as add_card; event; /api/followup auth; card API lists follow-ups; metrics reopened via the field; terminal command.

## External state

v0.18.0 released.

## Notes

- Subagent rules: NEVER pkill/killall; never board.py serve/serve stop from the worktree or main checkout; browser checks only on a throwaway copy with its own git init, killed by pid. No `timeout` binary.

## Evidence

- Tests: `python3 skills/kanban/board.py selftest; node --check board.js; claude plugin test .` -> board.py: selftest passed; 12 tests 0 fail (on 7f05cd3)
- Diff: 10 files changed, 194 insertions(+), 28 deletions(-)
- Commits: 7f05cd3 fix: follow-ups counted from fields, form only with a story; d5d66bf feat: follow-up asks on shipped cards
- Open findings: none
- [x] from an opened Shipped card the user adds a follow-up ask — browser check fu-1280.png, fu-375.png
- [x] the new card carries the shipped card's story and version, words verbatim, Shipped card unchanged — selftest + produced line with Follow-up of and Kind fields
- [x] Claude receives it and acts on it — web event + SKILL.md/flows read the story, Kind picks fix/ or feat/

## Release

v0.19.0 (2026-11-28): ef64dbf..7f05cd3. scripts/release.sh 0.19.0.
