# Scratchpad: Adaptive flow: the orchestrator plans each card

## Card line

- **Adaptive flow: the orchestrator plans each card** (asked 2026-11-29) — user: "orchestrator should be smart to create a steps. not eveetrhing should be followed all spec driven development and orchestrator can plan oprtimized tasks". Size: small. Phase: build. Branch: `feat/adaptive-flow`. Scratchpad: `docs/superpowers/scratchpads/adaptive-flow.md`.
  Accept: at sizing the lead writes a short per-card plan with only the steps that card needs and why; a low-risk small card can be built by 1 agent (or the lead) with no separate review, and a separate review, spec or plan is used only for large or risky cards; SKILL.md and the four flows say so and still keep the full suite at release only

## Card

user: "orchestrator should be smart to create a steps. not eveetrhing should be followed all spec driven development and orchestrator can plan oprtimized tasks" (asked 2026-11-29). Size: small.

## Steps

none

## Done

- [x] SKILL.md + 4 flows: the lead plans each card's steps — e68f4cc
- [x] Lead checked the diff; fixed 2 leftovers (QA full-suite wording, checklist at sizing) — 21deb74
- [x] Targeted doc-assert check passed; full suite in release.sh; shipped v0.34.0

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

## Evidence

- Tests: `targeted: the SKILL.md and flow doc asserts (full suite runs in release.sh)` -> doc asserts ok on 21deb74 (on 21deb74)
- Diff: 6 files changed, 16 insertions(+), 16 deletions(-)
- Commits: 21deb74 docs: QA uses targeted tests; checklist written at sizing; e68f4cc docs: the lead plans each card's steps
- Open findings: none
- Note: branch not rebased on main
- [x] the lead writes a per-card plan at sizing — SKILL.md step 3 writes ## Plan with who and why
- [x] low-risk small card is 1 agent or the lead, review only on risk triggers — SKILL.md step 6 planning rule; flows point to it
- [x] docs say so and keep the full suite at release only — SKILL.md step 7: targeted tests in QA, full suite in release.sh

## Retro

- Slowed us: 1 agent: the implementer; the lead reviewed the diff and fixed 2 leftover lines itself.
- Fix waves: 0
- Open findings at ship: none

## Release

v0.34.0, 2026-11-29: the lead plans each card's steps; low-risk cards use 1 agent
