# Scratchpad: Cut SKILL.md to a short outline around the role rules

## Card
user (2026-12-01): "Go" — approving the run lead's proposal: make the role rules the main guidance and cut SKILL.md's step-by-step prose to a short outline (~1,500-2,000 words), turning rules board.py or the hook already enforce into one-line pointers. Earlier user words: "Todays model powerfull they do not need more than 20 sentence guidance"; scope "It is plugin level". Follow-up of: docs/superpowers/cards/simplify-agents.md (v0.41.0). Kind: feature. Size: project. Spec: `docs/superpowers/specs/2026-12-01-skill-outline-design.md`. Plan: `docs/superpowers/plans/2026-12-01-skill-outline.md`.

## Prompt
In the plugin (not any user project), cut skills/kanban/SKILL.md from about 4,900 words to a short outline of about 1,500-2,000 words that makes the Role rules section the main guidance, and replace step-by-step prose and any rule that board.py or the hook already enforces in code with a one-line pointer to that code; keep each role at 20 sentences or fewer, lose no safety rule (the 38 mapped in docs/superpowers/specs/2026-12-01-simplify-agents-design.md must all still have a place), and confirm by running the existing selftest that counts role rules in the git group plus a check that SKILL.md is within the word range.

## Branch
feat/skill-outline

## Worktree
.claude/worktrees/skill-outline

## Head
none

## Step
7 Review (final_review)

## Steps
none

## Plan
- Size, Accept, spec delta + plan: card lead (no agent; the design is a re-layout of fixed text).
- Drift check at sizing and before ship: 1 research agent each (rule: Prompt present).
- Tasks 1-3 (reference.md, SKILL.md outline, word-range selftest): 1 implement agent (sonnet), runs selftest git.
- Final review: 1 final_review agent (opus); risk triggers: every run's instructions, safety rules. Checks 38-row map, route rows runnable, word count.
- QA: card lead runs `board.py selftest git` only; release.sh runs the full suite.

## Done
- [x] Size + Accept + spec + plan (card lead)
- [x] Drift check at sizing (research)
- [x] Task 1 reference.md — f7080e7
- [x] Task 2 SKILL.md outline — f7080e7
- [x] Task 3 selftest word range — f7080e7
- [ ] Task 4 final review (final_review)
- [ ] Drift check before ship (research)
- [ ] QA selftest git, evidence, release notes, retro
- [ ] Ship

## In flight
none

## Next action
Dispatch final_review (opus) on feat/skill-outline.

## Decisions
- my call: Size project; spec delta + plan — why: run lead's instruction and a 38-row safety map to update.
- my call: exact commands, card-lead brief, intake format, Pause now/Resume steps and scratchpad template move to new skills/kanban/reference.md; SKILL.md keeps Route table, Outline (step numbers 0-9 kept, flows cite them), short Scratchpad/Pause now/Resume/Blocked, Role rules unchanged — why: Role rules alone are 1,366 words, so the rest must fit ~550 words; headings Pause now/Scratchpad are named by board.py/hook messages.
- my call: flows, setup.md, update.md unchanged — why: they cite "SKILL.md step N", which the outline keeps.
- implementer (sonnet) stopped at 2,481 words: Role rules alone 1,366; it did not loosen the test (auto-mode refused). my call: keep the 2,000 ceiling, tighten Role rule wording and Character lines without dropping or renumbering any rule, cut Route/Outline/Blocked further (Blocked full text to reference.md) — why: user asked 1,500-2,000; rules unchanged in meaning. Lead did this fix itself (one fix round): SKILL.md 1,980 words, reference.md 2,085.
- drift check (research, sizing): Prompt adds per-role <=20 cap, the 38-row map and the selftest checks; drops nothing. my call: keep them — why: they guard existing rules and checks (no regression), the run lead's acceptance names them, and they add no feature.

## Open findings
none

## Tests
`python3 skills/kanban/board.py selftest git` -> board.py: selftest passed (git) on f7080e7 (worktree)

## External state
none

## Notes
- SKILL.md at v0.41.0: 4,925 words (wc -w); now 1,980 on f7080e7; Role rules section at L113 (Lead 15, Card lead 18, implement 11, review 8, final_review 9, research 7, optimizer 7 rules).

## Release
none

## Ledger
none
