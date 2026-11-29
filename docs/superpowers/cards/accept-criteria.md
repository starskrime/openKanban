# Scratchpad: Idea: Acceptance criteria on every card

## Card line

- **Idea: Acceptance criteria on every card** (asked 2026-11-28) — user: "Also, I want you to think about like a best practices of agentic development in Kanban board, and what user may want and what agent may want, or maybe what we may need actually to have correct SDLC lifecycle, you know. So bring that ideas to dashboard so we can add it to this solution.". Size: small. Phase: build. Branch: `feat/accept-criteria`. Scratchpad: `docs/superpowers/scratchpads/accept-criteria.md`. Idea 1 in `docs/ideas/2026-11-28-agentic-sdlc-ideas.md`.
  Note (you, 2026-11-29): go

## Card

user: "Also, I want you to think about like a best practices of agentic development in Kanban board, and what user may want and what agent may want, or maybe what we may need actually to have correct SDLC lifecycle, you know. So bring that ideas to dashboard so we can add it to this solution." (asked 2026-11-28). Idea 1 in docs/ideas/2026-11-28-agentic-sdlc-ideas.md. Note (you, 2026-11-29): go. Size: small.

## Steps

none

## Done

- [x] `Accept:` line on the card: board.py field, API, "Done when" in Overview, edit form on Backlog cards — 17ee31c
- [x] SKILL.md + flows: written at sizing, review checks it, one evidence --check per item (warning when missing) — 17ee31c
- [x] One review (sonnet) + one fix round — 11a4546 (never loses items, per-item errors, draft kept)
- [x] Lead ran the tests on 58e929a (selftest, node --check, validate, 36/36); shipped v0.32.0

## Decisions

- my call: Size small — idea 1 in the ideas doc: an `Accept:` line (1-3 checkable statements) on the card, written at sizing, shown and editable on the web board, checked by the review and listed as evidence checks at ship.
- my call: stored as an indented `  Accept: <a>; <b>; <c>` line under the card (like `Prompt:`), so card fields on the first line cannot be overridden; the lead writes it as "my call", the user can edit it on the web board.
- my call: no tests-role or step-log wording (lean flow since v0.28.1).

## Open findings

The Edit form's focus restore and kept draft are not tried in a real browser; the evidence warning counts checks, it does not match their text.

## Tests

selftest passed; node --check clean; validation passed; 36/0 — on 58e929a (lead)

## External state

none

## Notes

- The prompt optimizer already writes an "acceptance check" in Prompt: lines; reuse it when present.

## Evidence

- Tests: `selftest; node --check; plugin validate; plugin test` -> selftest passed; node --check clean; validation passed; 36 tests 0 fail on 58e929a (on 58e929a)
- Diff: 7 files changed, 173 insertions(+), 24 deletions(-)
- Commits: 58e929a fix: accept edit never loses items; clear errors; draft kept; 6c86d13 feat: acceptance criteria on every card
- Open findings: none
- [x] an Accept line on every card — Card.accept (1-3 items) on the card, written at sizing per SKILL.md + 4 flows
- [x] the user can edit it — /api/edit accept with clear per-item errors; Edit form on Backlog cards; never drops items
- [x] review and ship check against it — review brief checks Accept; evidence warns when Accept items outnumber --check

## Retro

- Slowed us: 3 agents (implementer, review, one fix round); the review caught a Save that could silently drop hand-written Accept items.
- Fix waves: 1
- Open findings at ship: The Edit form's focus restore and kept draft are not tried in a real browser; the evidence warning counts checks, it does not match their text.

## Release

v0.32.0, 2026-11-29, commits 17ee31c..58e929a
