# Scratchpad: Cut SKILL.md to a short outline around the role rules

## Card line

- **Cut SKILL.md to a short outline around the role rules** (asked 2026-12-01) — user: "Go". Size: project. Phase: qa. Scratchpad: `docs/superpowers/scratchpads/skill-outline.md`. Spec: `docs/superpowers/specs/2026-12-01-skill-outline-design.md`. Plan: `docs/superpowers/plans/2026-12-01-skill-outline.md`. Branch: `feat/skill-outline`. Follow-up of: `docs/superpowers/cards/simplify-agents.md`. Kind: feature.
  Prompt: In the plugin (not any user project), cut skills/kanban/SKILL.md from about 4,900 words to a short outline of about 1,500-2,000 words that makes the Role rules section the main guidance, and replace step-by-step prose and any rule that board.py or the hook already enforces in code with a one-line pointer to that code; keep each role at 20 sentences or fewer, lose no safety rule (the 38 mapped in docs/superpowers/specs/2026-12-01-simplify-agents-design.md must all still have a place), and confirm by running the existing selftest that counts role rules in the git group plus a check that SKILL.md is within the word range.
  Accept: SKILL.md is 1,500-2,000 words (wc -w) with Role rules unchanged as the main guidance and every enforced rule as a one-line pointer, and a git-group selftest asserts the range; every one of the 38 safety rules in the simplify-agents map still has a place (updated map in the spec); every route-table command can be run from SKILL.md plus reference.md alone
  Note (you, 2026-12-01): "Go" answers the run lead's proposal: make the role rules the main guidance and cut the step-by-step prose in SKILL.md to a short outline (about 1,500-2,000 words), turning rules that board.py or the hook already enforce into one-line pointers. Earlier: "Todays model powerfull they do not need more than 20 sentence guidance"; scope "It is plugin level".

## Card

user (2026-12-01): "Go" — approving the run lead's proposal: make the role rules the main guidance and cut SKILL.md's step-by-step prose to a short outline (~1,500-2,000 words), turning rules board.py or the hook already enforce into one-line pointers. Earlier user words: "Todays model powerfull they do not need more than 20 sentence guidance"; scope "It is plugin level". Follow-up of: docs/superpowers/cards/simplify-agents.md (v0.41.0). Kind: feature. Size: project. Spec: `docs/superpowers/specs/2026-12-01-skill-outline-design.md`. Plan: `docs/superpowers/plans/2026-12-01-skill-outline.md`.

## Prompt

In the plugin (not any user project), cut skills/kanban/SKILL.md from about 4,900 words to a short outline of about 1,500-2,000 words that makes the Role rules section the main guidance, and replace step-by-step prose and any rule that board.py or the hook already enforces in code with a one-line pointer to that code; keep each role at 20 sentences or fewer, lose no safety rule (the 38 mapped in docs/superpowers/specs/2026-12-01-simplify-agents-design.md must all still have a place), and confirm by running the existing selftest that counts role rules in the git group plus a check that SKILL.md is within the word range.

## Steps

none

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

## Decisions
- user in chat (2026-12-01), after ship had started (arrived while `board.py ship` ran): "Only 1 security rule should be . Nothing not reversible should do without user approval"; and on the run lead's question: "Approve once per run" (starting a run approves that run's ships: push, tag, release; any other irreversible act still needs explicit approval and goes to Blocked as "Waits on you: approve <what>"). my call: v0.42.0 was already merged and archived locally when it arrived, so it shipped as built (push approved by the run start); the one-security-rule rewrite of SKILL.md (replace the Never/safety prose with that rule; keep code-level guards; re-map the 38 rows as covered by the rule / enforced in code / dropped with a reason) is a follow-up card for the run lead.

- my call: Size project; spec delta + plan — why: run lead's instruction and a 38-row safety map to update.
- my call: exact commands, card-lead brief, intake format, Pause now/Resume steps and scratchpad template move to new skills/kanban/reference.md; SKILL.md keeps Route table, Outline (step numbers 0-9 kept, flows cite them), short Scratchpad/Pause now/Resume/Blocked, Role rules unchanged — why: Role rules alone are 1,366 words, so the rest must fit ~550 words; headings Pause now/Scratchpad are named by board.py/hook messages.
- my call: flows, setup.md, update.md unchanged — why: they cite "SKILL.md step N", which the outline keeps.
- implementer (sonnet) stopped at 2,481 words: Role rules alone 1,366; it did not loosen the test (auto-mode refused). my call: keep the 2,000 ceiling, tighten Role rule wording and Character lines without dropping or renumbering any rule, cut Route/Outline/Blocked further (Blocked full text to reference.md) — why: user asked 1,500-2,000; rules unchanged in meaning. Lead did this fix itself (one fix round): SKILL.md 1,980 words, reference.md 2,085.
- my call: keep reference.md and the word-range selftest despite the pre-ship drift note — why: the run lead's brief allows an appendix read only when needed, the range is SKILL.md's, and the prompt's acceptance names the check.
- final_review fixes (lead, one round, 0df428a): Scratchpad re-read/keep-current line (map row 15), gate refusal actions (paused -> Pause now, not in flight -> step 2), ref pointer for steps 3-8, follow-up optimizer context in reference § Intake, setup.md/update.md point to reference.md § Route cells, Card lead 4 'only at checkpoints', 10 '300 changed lines', review/final_review 'never the full suite'.
- drift check (research, sizing): Prompt adds per-role <=20 cap, the 38-row map and the selftest checks; drops nothing. my call: keep them — why: they guard existing rules and checks (no regression), the run lead's acceptance names them, and they add no feature.

## Open findings

- drift (research, pre-ship): reference.md is ~2,100 words, so total guidance ~4,100; follow-up idea: trim reference.md to command data only.

## Tests

`python3 skills/kanban/board.py selftest git` -> board.py: selftest passed (git) on 0df428a (rebased on main)

## External state

none

## Notes

- SKILL.md at v0.41.0: 4,925 words (wc -w); now 1,994 on 0df428a; reference.md ~2,110; Role rules section at L113 (Lead 15, Card lead 18, implement 11, review 8, final_review 9, research 7, optimizer 7 rules).

## Evidence

- Tests: `python3 skills/kanban/board.py selftest git` -> board.py: selftest passed (git) (on 0df428a)
- Diff: 5 files changed, 229 insertions(+), 218 deletions(-)
- Commits: 0df428a kanban: review fixes — scratchpad re-read and keep-current, gate refusal actions, ref pointer for steps 3-8, follow-up optimizer context, setup/update pointers; 3abc810 kanban: cut SKILL.md to an outline around the role rules; detail in reference.md; selftest checks 1,500-2,000 words
- Open findings: - drift (research, pre-ship): reference.md is ~2,100 words, so total guidance ~4,100; follow-up idea: trim reference.md to command data only.
- Note: branch not rebased on main
- [x] SKILL.md 1,500-2,000 words, Role rules main guidance, enforced rules as pointers, selftest asserts the range — wc -w 4,925 -> 1,994; test_git_safety.py word-range assert fails at 2,138 and 4,925, passes at 1,994; Role rules ~1,250 of 1,994 words
- [x] every one of the 38 safety rules still has a place — final_review walked all 38 rows of the updated map in the spec; 2 gaps (row 15 re-read/keep-current, gate refusal actions) fixed in 0df428a
- [x] every route-table command runnable from SKILL.md plus reference.md — final_review walked all 14 route rows and steps 3-8 incl. ship; card-lead brief byte-identical (cmp)

## Retro

- Slowed us: The implementer stopped at 2,481 words: the spec kept Role rules unchanged though they alone were 1,366 of a 2,000-word budget; the lead tightened them in its fix round.
- Fix waves: 0
- Open findings at ship: - drift (research, pre-ship): reference.md is ~2,100 words, so total guidance ~4,100; follow-up idea: trim reference.md to command data only.
Lesson candidate: Before fixing a word budget in a spec, measure the parts the spec keeps unchanged against it.

## Release

- SKILL.md is now a short outline (4,925 -> 1,994 words): the Role rules are the main guidance, and rules board.py or the hook enforce are one-line pointers.
- Exact commands and formats (intake card, card-lead brief, ship sequence, Pause now and Resume steps, scratchpad template) moved to the new skills/kanban/reference.md, read only when a step needs it.
- A selftest keeps SKILL.md within 1,500-2,000 words and checks reference.md holds the scratchpad headings and the card-lead brief.
- Role rules keep their count and numbering, with tighter wording; every safety rule still has a place (map in the spec).
