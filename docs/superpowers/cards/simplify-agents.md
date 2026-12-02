# Scratchpad: Simplify agents and skills: 20-sentence SDLC rules and a character per agent

## Card line

- ~~**Simplify agents and skills: 20-sentence SDLC rules and a character per agent**~~ (asked 2026-12-01) — user: "I want you check all agent and skills and simplify them having 20 sentence max mandatory sdlc specific rules for that agent and agent character". Size: project. Phase: qa. Branch: `feat/simplify-agents`. Scratchpad: `docs/superpowers/scratchpads/simplify-agents.md`. Spec: `docs/superpowers/specs/2026-12-01-simplify-agents-design.md`. Plan: `docs/superpowers/plans/2026-12-01-simplify-agents.md`.
  Prompt: Check every agent role and the skill in the openKanban plugin (orchestrator, card lead, implement, review, final_review, research, optimizer, and the kanban skill with its flows) and simplify each one so it has at most 20 sentences of mandatory SDLC-specific rules plus a clear agent character, keeping only this plugin's own roles and skill and not agents or skills of other plugins, and confirm by counting that no agent exceeds 20 sentences and each has an agent character.
  Accept: SKILL.md gives each of the 7 roles (lead, card lead, implement, review, final_review, research, optimizer) a one-line character and at most 20 rule sentences, and a selftest counts them; every safety rule SKILL.md and the flows enforce today maps to a place in the rewrite (spec inventory table), none dropped; SKILL.md plus flows are shorter in words and the touched selftest groups pass

## Card

user (asked 2026-12-01): "I want you check all agent and skills and simplify them having 20 sentence max mandatory sdlc specific rules for that agent and agent character". Size: ?. Earlier the same day the user sent the same ask without "sentence max" and interrupted before anything was done; this is the version to build.
user in chat (2026-12-01), on scope: "It is plugin level".
user in chat (2026-12-01): "Todays model powerfull they do not need more than 20 sentence guidance".
Size: project. Spec: `docs/superpowers/specs/2026-12-01-simplify-agents-design.md`. Plan: `docs/superpowers/plans/2026-12-01-simplify-agents.md`.

## Prompt

Check every agent role and the skill in the openKanban plugin (orchestrator, card lead, implement, review, final_review, research, optimizer, and the kanban skill with its flows) and simplify each one so it has at most 20 sentences of mandatory SDLC-specific rules plus a clear agent character, keeping only this plugin's own roles and skill and not agents or skills of other plugins, and confirm by counting that no agent exceeds 20 sentences and each has an agent character.

## Steps

none

## Done

- [x] Size + Accept + spec + plan (card lead) — spec gate passed (gates off)
- [x] Task 1 Role rules in SKILL.md + selftest counting them — 12647e2
- [x] Task 2 Simplify SKILL.md around the role rules — e3bc9d1
- [x] Task 3 Slim the four flows to framework-specific steps — a407f06
- [x] Task 4 Trim setup.md and update.md — 691466d
- [x] Final review (final_review) — pass; 3 minor + 2 nits; fixed in c285b4a (one round, checked by lead)
- [x] Drift check (research) — no drift; setup/update edits are in scope ("all agent and skills"), the selftest backs "confirm by counting"
- [x] QA targeted tests (selftest git on c285b4a), evidence, release notes, retro
- [ ] Ship

## Decisions

- user's answer: scope is plugin level ("It is plugin level") = this plugin's roles (orchestrator/lead, card lead, implement, review, final_review, research, optimizer) and its skill files (SKILL.md, flows, setup.md, update.md); not other plugins.
- user: models need no more than 20 sentences of guidance -> each role <=20 rule sentences, cut explanation the model does not need (not just reformat); rules board.py/hook enforce in code become short pointers; no safety rule lost.
- my call: role sections live in SKILL.md `## Role rules` (one `### <role>` each: `Character:` line + numbered one-sentence rules), not a new file — why: SKILL.md is always loaded for the lead and read by every card lead, so no extra read step can be skipped; briefs paste the role's section.
- my call: flows keep only framework-specific steps and point to SKILL.md for the common Size/Accept/gates/isolate/review/ship procedure — why: the ship and gate paragraphs are copied 4-5 times today.
- my call: setup.md and update.md are interactive command scripts, not agent roles; trim only, keep every user-safety step (ask before specify init, never invent a notify command, never edit user settings).
- my call: plan = 1 implement agent (sonnet) for tasks 1-3, then 1 final_review (opus) — why: risk triggers (every run's instructions, safety rules); the role texts are fixed in the spec so the implementer copies, not designs.

## Open findings

none (review nit left by choice: explicit Phase: review/qa notes dropped; the general Phase rule covers them)

## Tests

`python3 skills/kanban/board.py selftest git` -> "board.py: selftest passed (git)" on c285b4a (rebased on main)

## External state

none

## Notes

- Sizes: SKILL.md 4,628 words; flows superpowers 1,227, plain 969, speckit 1,159, bmad 1,046; setup.md 1,236; update.md 382.
- Words SKILL.md+4 flows: 9,029 -> 5,843 (SKILL.md 4,628 -> 4,907 incl ~1,500 words of Role rules; flows 4,401 -> 936); setup 1,236 -> 1,189; update 382 -> 375.
- No agents/ dir in the plugin; roles are defined in SKILL.md and briefs are written by the lead.

## Evidence

- Tests: `python3 skills/kanban/board.py selftest git` -> board.py: selftest passed (git) (on c285b4a)
- Diff: 8 files changed, 185 insertions(+), 163 deletions(-)
- Commits: c285b4a kanban: review fixes — lead checks Accept without a review, framework skill in briefs, role check rejects wrapped lines; 09e029c kanban: trim setup.md and update.md wording; 861c9b4 kanban: slim the four flows to what each framework adds; 7436d1d kanban: simplify SKILL.md around the role rules; 4e4bf90 kanban: Role rules in SKILL.md and a selftest for them
- Open findings: none (review nit left by choice: explicit Phase: review/qa notes dropped; the general Phase rule covers them)
- Note: branch not rebased on main
- [x] 7 roles each have one Character line and <=20 one-sentence rules, counted by a selftest — SKILL.md ## Role rules (Lead 15, Card lead 18, implement 11, review 8, final_review 9, research 7, optimizer 7); test_git_safety.py role-rules check passes and fails on a 21-rule role, a 2-sentence rule or a wrapped line
- [x] no safety rule dropped — final_review checked all 38 inventory rows of the spec against old SKILL.md, flows, setup.md and update.md: none dropped; its 3 minor findings fixed in c285b4a
- [x] SKILL.md plus flows shorter and touched groups pass — wc -w 9,029 -> 5,843 (flows 4,401 -> 936); selftest git passed on c285b4a

## Retro

- Slowed us: Nothing slowed us.
- Fix waves: 0
- Open findings at ship: none (review nit left by choice: explicit Phase: review/qa notes dropped; the general Phase rule covers them)

## Release

- Every agent role (lead, card lead, implement, review, final_review, research, optimizer) now has a one-line character and at most 20 one-sentence mandatory rules, in SKILL.md `## Role rules`; briefs paste the role's section.
- The skill is shorter: SKILL.md plus the four flows went from 9,029 to 5,843 words; the flows keep only what their framework adds and point to SKILL.md for the common steps.
- No safety rule was dropped: each one is mapped in the spec's rule inventory.
- A selftest counts the role rules (7 roles, one Character sentence, 1 to 20 one-sentence rules).
