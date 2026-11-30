# Scratchpad: Adaptive flow: the orchestrator plans each card

## Card
user: "orchestrator should be smart to create a steps. not eveetrhing should be followed all spec driven development and orchestrator can plan oprtimized tasks" (asked 2026-11-29). Size: small.

## Branch
feat/adaptive-flow

## Worktree
.claude/worktrees/adaptive-flow

## Head
none

## Step
6 Build

## Steps
none

## Done
- [ ] SKILL.md + 4 flows: the lead plans each card's steps (implementer, sonnet)
- [ ] Lead checks the diff (no review agent: text-only, low risk — this card's own plan)
- [ ] Targeted check of the doc asserts; full suite in release.sh; ship

## In flight
implementer (sonnet)

## Next action
On the implementer's report: check the diff myself, then ship.

## Decisions
- Plan for this card (the new rule applied to itself): 1 implementer for the text; the lead reviews the diff; no review agent, no spec, no plan doc — risk is low (rule text only, no code path).
- my call: the plan is written in the scratchpad's `## Plan` section at sizing: each step, who does it (lead / 1 agent / review agent), and why; risk triggers for a separate review: shipping/release, security or tokens, data writes to backlog.md or user files, concurrency, anything the user marked risky.
- my call: the framework (Superpowers etc.) is a toolbox: its skills are used where they help (TDD for code, brainstorming for unclear asks, writing-plans for multi-task cards), not as a fixed chain.

## Open findings
none

## Tests
none

## External state
none

## Notes
- Measured: 73 implementers vs ~250 checking agents in one day (docs/research/2026-11-29-slowness-root-causes.md).
- Keep: full suite only in release.sh; merge in its own call and verify the code on main before release.

## Release
none

## Ledger
none
