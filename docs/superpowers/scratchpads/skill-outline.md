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
0df428a8ec352eb50936c86d6c1321287f5e9792

## Step
8 Ship (QA done)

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
- [x] Task 4 final review (final_review) — approve with fixes; 2 important + 4 minor fixed in 0df428a (one round, lead)
- [x] Drift check before ship (research) — mild: reference.md (2,085 words) and the selftest; kept (my call)
- [ ] QA selftest git, evidence, release notes, retro
- [ ] Ship

## In flight
none

## Next action
board.py evidence, Release, retro, then board.py ship skill-outline.

## Decisions
- my call: Size project; spec delta + plan — why: run lead's instruction and a 38-row safety map to update.
- my call: exact commands, card-lead brief, intake format, Pause now/Resume steps and scratchpad template move to new skills/kanban/reference.md; SKILL.md keeps Route table, Outline (step numbers 0-9 kept, flows cite them), short Scratchpad/Pause now/Resume/Blocked, Role rules unchanged — why: Role rules alone are 1,366 words, so the rest must fit ~550 words; headings Pause now/Scratchpad are named by board.py/hook messages.
- my call: flows, setup.md, update.md unchanged — why: they cite "SKILL.md step N", which the outline keeps.
- implementer (sonnet) stopped at 2,481 words: Role rules alone 1,366; it did not loosen the test (auto-mode refused). my call: keep the 2,000 ceiling, tighten Role rule wording and Character lines without dropping or renumbering any rule, cut Route/Outline/Blocked further (Blocked full text to reference.md) — why: user asked 1,500-2,000; rules unchanged in meaning. Lead did this fix itself (one fix round): SKILL.md 1,980 words, reference.md 2,085.
- my call: keep reference.md and the word-range selftest despite the pre-ship drift note — why: the run lead's brief allows an appendix read only when needed, the range is SKILL.md's, and the prompt's acceptance names the check.
- final_review fixes (lead, one round, 0df428a): Scratchpad re-read/keep-current line (map row 15), gate refusal actions (paused -> Pause now, not in flight -> step 2), ref pointer for steps 3-8, follow-up optimizer context in reference § Intake, setup.md/update.md point to reference.md § Route cells, Card lead 4 'only at checkpoints', 10 '300 changed lines', review/final_review 'never the full suite'.
- drift check (research, sizing): Prompt adds per-role <=20 cap, the 38-row map and the selftest checks; drops nothing. my call: keep them — why: they guard existing rules and checks (no regression), the run lead's acceptance names them, and they add no feature.

## Open findings
- review minor left by choice: review 6/final_review 7 'never the full suite' restored; none else open.
- drift (research, pre-ship): reference.md is ~2,100 words, so total guidance ~4,100; follow-up idea: trim reference.md to command data only.

## Tests
`python3 skills/kanban/board.py selftest git` -> board.py: selftest passed (git) on 0df428a (rebased on main)

## External state
none

## Notes
- SKILL.md at v0.41.0: 4,925 words (wc -w); now 1,994 on 0df428a; reference.md ~2,110; Role rules section at L113 (Lead 15, Card lead 18, implement 11, review 8, final_review 9, research 7, optimizer 7 rules).

## Release
none

## Ledger
none
