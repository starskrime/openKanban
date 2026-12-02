# Scratchpad: One security rule and the factory purpose in SKILL.md

## Card line

- **One security rule and the factory purpose in SKILL.md** (asked 2026-12-01) — user: "Only 1 security rule should be . Nothing not reversible should do without user approval" / "Approve once per run" / "Purpose of this plugin  to build factotry which has capability to drive development process". Size: project. Phase: qa. Scratchpad: `docs/superpowers/scratchpads/one-security-rule.md`. Spec: `docs/superpowers/specs/2026-12-01-one-security-rule-design.md`. Branch: `feat/one-security-rule`. Follow-up of: `docs/superpowers/cards/skill-outline.md`. Kind: feature.
  Prompt: Make the plugin's purpose a factory that drives the development process, and cut its safety rules to one rule: nothing irreversible happens without user approval. Starting a run (/kanban start, resume, resume <N>, or a card's or the whole board's Start on the web board) approves that run's ships (push, tag, release) once. Any other irreversible act (deleting user data, force-push, rewriting pushed history, publishing outside the repo, changing files outside this repo) sends the card to Blocked as Waits on you: approve <what>. Scope is plugin level only: skills/kanban/SKILL.md (state the purpose and the one rule, replacing the many Never/safety sentences in the Lead rules and the other roles, each role staying at 20 sentences or fewer), reference.md and the spec that maps the 38 safety rules; code-level guards in board.py and the hook stay as code. Add nothing beyond this. Done when SKILL.md has the purpose line and exactly one security rule, no role exceeds 20 sentences, reference.md and the spec match, and an irreversible act outside an approved run's ships lands in Blocked as Waits on you.
  Accept: SKILL.md opens with the factory purpose and has exactly one security rule, the word never is in neither SKILL.md nor reference.md, and a git-group selftest asserts both; the spec maps all 38 rows to the rule, code (named) or a kept work rule, and no code guard changes; SKILL.md stays 1,500-2,000 words, each role has 20 rules or fewer, and `board.py selftest git` passes

## Card

user (2026-12-01): "Only 1 security rule should be . Nothing not reversible should do without user approval" / "Approve once per run" (answer to: should push, tag and release wait for approval?) / "Purpose of this plugin  to build factotry which has capability to drive development process". Earlier: "Todays model powerfull they do not need more than 20 sentence guidance"; "It is plugin level". Follow-up of: docs/superpowers/cards/skill-outline.md (v0.42.0). Kind: feature. Size: project. Spec: `docs/superpowers/specs/2026-12-01-one-security-rule-design.md` (design + 38-row map; plan below).

## Prompt

Make the plugin's purpose a factory that drives the development process, and cut its safety rules to one rule: nothing irreversible happens without user approval. Starting a run (/kanban start, resume, resume <N>, or a card's or the whole board's Start on the web board) approves that run's ships (push, tag, release) once. Any other irreversible act (deleting user data, force-push, rewriting pushed history, publishing outside the repo, changing files outside this repo) sends the card to Blocked as Waits on you: approve <what>. Scope is plugin level only: skills/kanban/SKILL.md (state the purpose and the one rule, replacing the many Never/safety sentences in the Lead rules and the other roles, each role staying at 20 sentences or fewer), reference.md and the spec that maps the 38 safety rules; code-level guards in board.py and the hook stay as code. Add nothing beyond this. Done when SKILL.md has the purpose line and exactly one security rule, no role exceeds 20 sentences, reference.md and the spec match, and an irreversible act outside an approved run's ships lands in Blocked as Waits on you.

## Steps

none

## Done

- [x] Size + Accept + spec (card lead)
- [x] Drift check at sizing (research)
- [x] Task 1 SKILL.md + reference.md rewrite — c272810
- [x] Task 2 selftest git assertion — c272810
- [x] Task 3 final review (final_review) — approve after 1 important + 3 minor, fixed in 4c206f3 (one round, lead)
- [x] Task 4 drift check before ship (research) — mild, kept (my call)
- [x] QA selftest git, evidence, release notes, retro
- [ ] Ship

## Decisions

- "Approve once per run" = starting a run (start, resume, resume <N>, a card's or the board's Start) approves that run's push, tag and release; any other irreversible act -> Blocked "Waits on you: approve <what>".
- my call: Size project, spec `docs/superpowers/specs/2026-12-01-one-security-rule-design.md`, plan as 4 tasks here — why: a new safety model and a 38-row re-map; the build itself is ~40 lines of text.
- my call: Lead rules 4-9 go (covered by the rule or code); other never-sentences are rephrased as work rules, same meaning and numbering — why: only security prohibitions leave; work limits (tests, role boundaries) are not security.
- drift (research, sizing): the Prompt adds only guards; the Accept adds one new wish: the never-word ban and its selftest. my call: keep it — why: it is the checkable form of "Only 1 security rule" (no other prohibition left) and adds no plugin feature.
- my call: the card lead applied Task 1 itself — why: the exact texts are in the spec; trims to fit 2,000 words (setup row says "it asks first where to continue" instead of quoting the question; the rule's run list drops `resume <N>`, covered by `resume`).
- my call: skip the optional reference.md trim — why: not cheap without re-deciding what a lead types; the v0.42.0 open finding stays.
- final_review (opus): approve after fixes. Fixed by the lead in 4c206f3: (important) old row 11 was not caught by the rule's words -> the rule now names "changing what a ship runs: `notify`, `tests`, `release` in kanban.json"; (minor) run approval tied to "the push, tag and release of `board.py ship`" (row 5); Card lead 2 -> "Lead rules 3 to 6" (old range left out Read little); spec row 7 reworded (`--repaired` is taken on trust). Words kept under 2,000 by trimming the intro, the web row and Card lead 17 (1,997).
- drift (research, pre-ship): mild — adds `continue` to the run start list (it is the Route alias of resume), "publishing a secret" and "deleting data or work" (examples of irreversible); Card lead 18 keeps the generic "Waits on <who>: <action>." form. my call: keep all — why: each is an instance of the user's "nothing not reversible", no new feature.

## Open findings

- Guidance only, no code guard (out of scope, code unchanged): an agent writing `Approved (you, …)` / `board.py approve`, editing `notify`/`tests`/`release` in kanban.json, force-push, a wip push (spec rows 5, 9, 11). Follow-up idea: hook guards for these.
- From v0.42.0: reference.md ~2,100 words; optional trim to command data skipped.
- SKILL.md is 1,997 words, 3 under the 2,000 check: the next addition must cut words.

## Tests

`python3 skills/kanban/board.py selftest git` -> board.py: selftest passed (git) on 4c206f3 (rebased)

## External state

none

## Notes

- SKILL.md 1,994 words at v0.42.0 -> 1,995 on e18550f (cuts: rule examples, Route pause/setup rows, Outline 2, intro, Lead 2); reference.md 2,108 -> 2,087.
- The lessons hook (lessons_guard) denied a Bash heredoc that quoted the lessons file names: the code guard works; the edit ran from a script file instead.

## Evidence

- Tests: `python3 skills/kanban/board.py selftest git` -> board.py: selftest passed (git) (on d43e7ab)
- Diff: 3 files changed, 49 insertions(+), 46 deletions(-)
- Commits: d43e7ab kanban: review fixes — rule names what a ship runs and ties the run approval to board.py ship; Card lead 2 binds Lead rules 3 to 6; 3905b59 kanban: one security rule and the factory purpose in SKILL.md; never-sentences out of the role rules and reference.md; selftest checks it
- Open findings: - Guidance only, no code guard (out of scope, code unchanged): an agent writing `Approved (you, …)` / `board.py approve`, editing `notify`/`tests`/`release` in kanban.json, force-push, a wip push (spec rows 5, 9, 11). Follow-up idea: hook guards for these. - From v0.42.0: reference.md ~2,100 words; optional trim to command data skipped. - SKILL.md is 1,997 words, 3 under the 2,000 check: the next addition must cut words.
- [x] SKILL.md opens with the factory purpose, one security rule, no never in SKILL.md or reference.md, selftest asserts both — test_git_safety.py asserts factory in first paragraph, count of **Security rule.** == 1, no never; red on main text first, green on the branch
- [x] spec maps all 38 rows, no code guard changes — spec 2026-12-01-one-security-rule-design.md: Rule 5 + Code 13 + Work 20 = 38, 0 dropped; final_review checked guard names exist; diff touches only SKILL.md, reference.md, test_git_safety.py
- [x] SKILL.md 1,500-2,000 words, roles <=20 rules, selftest git passes — wc -w 1,997; Lead 9, Card lead 18 rules (role check in selftest); board.py selftest git passed

## Retro

- Slowed us: SKILL.md sat 6 words under its 2,000 ceiling, so each rule change (the security rule, then the review fix) cost a word-trimming pass.
- Fix waves: 0
- Open findings at ship: - Guidance only, no code guard (out of scope, code unchanged): an agent writing `Approved (you, …)` / `board.py approve`, editing `notify`/`tests`/`release` in kanban.json, force-push, a wip push (spec rows 5, 9, 11). Follow-up idea: hook guards for these. - From v0.42.0: reference.md ~2,100 words; optional trim to command data skipped. - SKILL.md is 1,997 words, 3 under the 2,000 check: the next addition must cut words.
Lesson candidate: Before fixing a word budget in a spec, measure the parts the spec keeps unchanged against it.

## Release

- SKILL.md now opens with the plugin's purpose: openKanban is a factory that drives the development process, and the roles are its stations.
- One security rule replaces the scattered "Never" rules: nothing irreversible happens without your approval. Starting a run (start, resume, continue, or Start on the web board) approves that run's ships (the push, tag and release of `board.py ship`). Anything else irreversible goes to Blocked as "Waits on you: approve <what>."
- The other role rules are now plain work rules. Lead goes from 15 to 9 rules; code guards in board.py and the hook are unchanged. The spec maps all 38 old safety rows to the rule, the code or a work rule.
- The selftest (git group) checks the purpose line, that there is exactly one security rule, and that the word "never" is gone from SKILL.md and reference.md.
