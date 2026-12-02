# Scratchpad: One security rule and the factory purpose in SKILL.md

## Card
user (2026-12-01): "Only 1 security rule should be . Nothing not reversible should do without user approval" / "Approve once per run" (answer to: should push, tag and release wait for approval?) / "Purpose of this plugin  to build factotry which has capability to drive development process". Earlier: "Todays model powerfull they do not need more than 20 sentence guidance"; "It is plugin level". Follow-up of: docs/superpowers/cards/skill-outline.md (v0.42.0). Kind: feature. Size: project. Spec: `docs/superpowers/specs/2026-12-01-one-security-rule-design.md` (design + 38-row map; plan below).

## Prompt
Make the plugin's purpose a factory that drives the development process, and cut its safety rules to one rule: nothing irreversible happens without user approval. Starting a run (/kanban start, resume, resume <N>, or a card's or the whole board's Start on the web board) approves that run's ships (push, tag, release) once. Any other irreversible act (deleting user data, force-push, rewriting pushed history, publishing outside the repo, changing files outside this repo) sends the card to Blocked as Waits on you: approve <what>. Scope is plugin level only: skills/kanban/SKILL.md (state the purpose and the one rule, replacing the many Never/safety sentences in the Lead rules and the other roles, each role staying at 20 sentences or fewer), reference.md and the spec that maps the 38 safety rules; code-level guards in board.py and the hook stay as code. Add nothing beyond this. Done when SKILL.md has the purpose line and exactly one security rule, no role exceeds 20 sentences, reference.md and the spec match, and an irreversible act outside an approved run's ships lands in Blocked as Waits on you.

## Branch
none

## Worktree
none

## Head
none

## Step
4 Spec and plan (card lead)

## Steps
none

## Plan
Size project: a spec delta (new 38-row map) on the skill-outline spec; the plan is these tasks (no separate plan file: 4 short tasks, exact texts in the spec).
- Task 1 SKILL.md + reference.md rewrite — card lead (exact texts are in the spec, a mechanical apply; an implementer would add a handoff and no judgment)
- Task 2 selftest git: one Security rule, factory purpose, no "never" in SKILL.md/reference.md — card lead (assert first, see it fail on main's text)
- Task 3 final review — final_review (opus), one: safety-relevant; checks the map, that no code guard was removed, the counts
- Task 4 drift check before ship — research (sonnet)

## Done
- [x] Size + Accept + spec (card lead)
- [x] Drift check at sizing (research)
- [ ] Task 1 SKILL.md + reference.md rewrite
- [ ] Task 2 selftest git assertion
- [ ] Task 3 final review (final_review)
- [ ] Task 4 drift check before ship (research)
- [ ] QA selftest git, evidence, release notes, retro
- [ ] Ship

## In flight
none

## Next action
Commit the spec checkpoint, run `board.py approval one-security-rule spec`, isolate on feat/one-security-rule.

## Decisions
- "Approve once per run" = starting a run (start, resume, resume <N>, a card's or the board's Start) approves that run's push, tag and release; any other irreversible act -> Blocked "Waits on you: approve <what>".
- my call: Size project, spec `docs/superpowers/specs/2026-12-01-one-security-rule-design.md`, plan as 4 tasks here — why: a new safety model and a 38-row re-map; the build itself is ~40 lines of text.
- my call: Lead rules 4-9 go (covered by the rule or code); other never-sentences are rephrased as work rules, same meaning and numbering — why: only security prohibitions leave; work limits (tests, role boundaries) are not security.
- drift (research, sizing): the Prompt adds only guards; the Accept adds one new wish: the never-word ban and its selftest. my call: keep it — why: it is the checkable form of "Only 1 security rule" (no other prohibition left) and adds no plugin feature.
- my call: skip the optional reference.md trim — why: not cheap without re-deciding what a lead types; the v0.42.0 open finding stays.

## Open findings
- From v0.42.0: SKILL.md has 6 words to spare under its 2,000-word check; reference.md is ~2,100 words (optional trim to command data only, run lead's offer).

## Tests
none yet

## External state
none

## Notes
none

## Release
none

## Ledger
none
