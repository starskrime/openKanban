# Scratchpad: Agentic SDLC best practices: ideas for the board

## Card
user: "Also, I want you to think about like a best practices of agentic development in Kanban board, and what user may want and what agent may want, or maybe what we may need actually to have correct SDLC lifecycle, you know. So bring that ideas to dashboard so we can add it to this solution." (asked 2026-11-28). Size: small (research + proposal cards, no code).

## Prompt
Research best practices for agentic development on a kanban board and what the user and the agent each need for a correct SDLC lifecycle, then propose the resulting ideas for the dashboard. Scope: research and proposals only, with each idea added to the board as a proposal card so the user can choose which to build. Constraints: do not implement or invent features beyond proposing; state each idea's benefit for the user or for the agent, and keep it consistent with the existing intake, spec and plan, build, review and ship flow. Acceptance check: the board holds a clear set of proposal cards, each saying what it adds and who benefits, and nothing is built yet.

## Branch
none (my call: research and backlog cards only; nothing to build, test or release)

## Worktree
none

## Head
none

## Step
3 Research

## Done
none

## In flight
none

## Next action
Research agent writes docs/ideas/2026-11-28-agentic-sdlc-ideas.md (ideas, who benefits, how each fits the lifecycle).

## Decisions
- my call: no branch/worktree/release — the deliverable is a research doc plus proposal cards; nothing in the plugin changes.
- my call: each idea becomes a backlog card with `HOLD: proposal — pick it to build` so the board never builds it until the user removes the HOLD (the board's pick skips HOLD cards).
- my call: skip ideas already on the board (Start button, edit/remove cards, feature-branch flow, Graphify button, board pane mod) — mention them as covered.

## Open findings
none

## Tests
none (no code)

## External state
v0.4.7 released.

## Notes
none

## Release
none (no code change; research doc + proposal cards on main)

## Ledger
none
