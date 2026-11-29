# Scratchpad: Idea: Definition of Ready and Definition of Done checklists

## Card
user: "Also, I want you to think about like a best practices of agentic development in Kanban board, and what user may want and what agent may want, or maybe what we may need actually to have correct SDLC lifecycle, you know. So bring that ideas to dashboard so we can add it to this solution." (asked 2026-11-28). Idea 11 in docs/ideas/2026-11-28-agentic-sdlc-ideas.md. Note (you, 2026-11-29): go. Size: small.

## Branch
feat/ready-done

## Worktree
.claude/worktrees/ready-done

## Head
none

## Step
6 Build

## Steps
none

## Done
- [ ] Config `ready` and `done` lists (built-in checks), on the setup and Configuration pages
- [ ] gate refuses build until ready; ship refuses until done; messages name what is missing
- [ ] SKILL.md + flows (lean)
- [ ] One review (review role)
- [ ] Lead runs the tests, ship

## In flight
implementer (sonnet)

## Next action
On the implementer's report: one review, then the lead runs the tests.

## Decisions
- my call: built-in checks only, no free-form items — ready: `size` (Size is small or project), `accept` (an Accept line with 1-3 valid items); done: `tests` (evidence has a Tests passed line), `checks` (one evidence --check per Accept item), `release` (scratchpad Release filled). Defaults: all on.
- my call: `board.py gate` checks ready when the card is at the build step (Phase build) and refuses with the missing items; `ship` and `approval <slug> ship` check done. Autonomous: the lead fixes what it can itself (sizes, writes Accept); only a user-only gap goes to Blocked.
- my call: kanban.json `ready: [...]` and `done: [...]`, empty list = off; shown as checkboxes on the setup/Configuration page.
- Accept line written by the lead at sizing (v0.32.0 rule).

## Open findings
none

## Tests
none

## External state
none

## Notes
- Idea 11 overlaps ideas 1 (Accept, v0.32.0) and 2 (evidence, v0.15.0); reuse both.

## Release
none

## Ledger
none
