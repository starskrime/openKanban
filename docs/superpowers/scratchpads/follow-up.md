# Scratchpad: Follow-up ask on a shipped card

## Card
user: "we need to have option to open shipped ticket and add follow up ask where agent will use that info do fix bug or add feature" (asked 2026-11-28). Size: small (one API, modal section, SKILL lines). Moved to the top of Backlog by the user on the web board.

## Prompt
From an opened Shipped card, the user can add a follow-up ask, such as a bug to fix or a feature to add on top of it. The ask becomes work the agent picks up, carrying the shipped card's info (its story, release version and what was done), with the user's follow-up words kept verbatim. The Shipped card stays as history, the new work uses the same card format, and it reaches Claude like other web board changes. Done when opening a Shipped card, adding a follow-up ask, and seeing Claude receive it with that card's info and act on it.

## Branch
feat/follow-up

## Worktree
.claude/worktrees/follow-up

## Head
none yet

## Step
6 Build

## Done
none

## In flight
none

## Next action
Implementer: Follow up section in the Shipped modal + /api/followup + add_card fields + SKILL.md/flows reading the story.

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

## Release
none yet

## Ledger
none
