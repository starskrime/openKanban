# Scratchpad: Idea: Acceptance criteria on every card

## Card
user: "Also, I want you to think about like a best practices of agentic development in Kanban board, and what user may want and what agent may want, or maybe what we may need actually to have correct SDLC lifecycle, you know. So bring that ideas to dashboard so we can add it to this solution." (asked 2026-11-28). Idea 1 in docs/ideas/2026-11-28-agentic-sdlc-ideas.md. Note (you, 2026-11-29): go. Size: small.

## Branch
feat/accept-criteria

## Worktree
.claude/worktrees/accept-criteria

## Head
none

## Step
6 Build

## Steps
none

## Done
- [ ] `Accept:` line on the card (board.py field, API, card window Overview, editable on the web board)
- [ ] SKILL.md + flows: written at sizing (my call, from the prompt's acceptance check), review and evidence check against it
- [ ] One review (review role)
- [ ] Lead runs the tests, ship

## In flight
implementer (sonnet)

## Next action
On the implementer's report: one review, then the lead runs the tests.

## Decisions
- my call: Size small — idea 1 in the ideas doc: an `Accept:` line (1-3 checkable statements) on the card, written at sizing, shown and editable on the web board, checked by the review and listed as evidence checks at ship.
- my call: stored as an indented `  Accept: <a>; <b>; <c>` line under the card (like `Prompt:`), so card fields on the first line cannot be overridden; the lead writes it as "my call", the user can edit it on the web board.
- my call: no tests-role or step-log wording (lean flow since v0.28.1).

## Open findings
none

## Tests
none

## External state
none

## Notes
- The prompt optimizer already writes an "acceptance check" in Prompt: lines; reuse it when present.

## Release
none

## Ledger
none
