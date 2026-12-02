# Scratchpad: Cut reference.md to data only

## Card
user (2026-12-01): "Deal . Go for it" — accepting the run lead's proposal to cut skills/kanban/reference.md to data only (under ~1,000 words) with a test that every ref § pointer in SKILL.md lands on a section. Follow-up of: docs/superpowers/cards/one-security-rule.md (v0.43.0). Kind: feature. Size: small.

## Prompt
Cut skills/kanban/reference.md (about 2,090 words, read only when SKILL.md points to a ref § section) to data only, ideally under 1,000 words, at plugin level only, keeping the intake card format, the card-lead brief, the scratchpad template (17 headings), the exact route-cell texts for setup/update/backlog add, and the Blocked Waits on line, and dropping step-detail prose (Pick, steps 3-8, live checklist, Pause now, Resume details) that repeats the role rules, the flows or board.py's own refusal messages; keep SKILL.md at or under its 2,000-word check (now 1,997) with its one security rule and keep the code guards, and add a test that every ref § pointer in SKILL.md lands on an existing section of reference.md, which must pass.

## Branch
feat/reference-data-only

## Worktree
/Users/bakirtalibov/Desktop/claude-kanban/.claude/worktrees/reference-data-only

## Head
8c788d2

## Step
7 Review

## Steps
none

## Plan
Small card. 1 implementer (sonnet, superpowers:test-driven-development) in the worktree: rewrite reference.md to data, fix pointers in SKILL.md/setup.md/update.md, add the pointer test to the git group's doc block (test_git_safety.py ~L515). Lead checks the diff against Accept (no separate review: doc-only, under ~300 lines, no risk trigger). Tests: `board.py selftest git` only.
Keep in reference.md: Route cells (setup, update, backlog add; drop web: SKILL row + Web events line say it), Intake (card format, several tasks, commit cmd, optimizer para), Pick (outcomes terse), Card lead brief, Steps 3 to 8 (only command/format data: Accept line format, worktree path cmd, evidence/retro syntax, checkpoints, Done `Task <n>` format, post-ship Shipped line/cleanup/notify/graphify), Pause now and Resume (only the extras not in SKILL.md), Blocked (Waits on line + notify cmd), Scratchpad template unchanged.

## Done
- [x] Size + Accept + plan (card lead)
- [x] Build: reference.md cut, pointers fixed, pointer test (implement) — 8c788d2
- [ ] Review: lead checks diff against Accept
- [ ] Tests: board.py selftest git
- [ ] Ship

## In flight
none

## Next action
Lead checks diff against Accept, rebase, move qa.

## Decisions
my call: Size small — why: two doc files and one test block, no new design.
my call: no separate review — why: doc-only change, no risk trigger, run lead said lead checks diff.
my call: drop the `web` route cell — why: SKILL.md's `web` row and Web events line already say it; not in the keep list.
my call: Accept word cap 1,200 not 1,000 — why: the verbatim data kept (route cells, card-lead brief, template, intake format, Blocked line) is ~650 words and the step data ~500; user said "probably"/"ideally" under 1,000; result 1,196 (lesson L1e31ea).
my call: drift check done by the lead, no research agent — why: Prompt and Note match the user's accepted proposal; nothing added or dropped beyond the 1,000 "ideally".
my call: pointer test also scans setup.md/update.md "reference.md § " — why: they point at Route cells too.

## Open findings
none

## Tests
none yet

## External state
none

## Notes
- reference.md 2,087 words at v0.43.0; SKILL.md 1,997 words (cap 2,000, test test_git_safety.py:517).
- ref pointers: SKILL.md L35,36,44 (Route cells), L49 (Intake), L50 (Pick, Card lead), L59 (Steps 3 to 8), L78 (Blocked); "Full steps: ref." (Pause now), "full steps in ref" (Resume); setup.md:3, update.md:3 "reference.md § Route cells". Flows: none.
- Existing check test_git_safety.py:521: all HEADINGS + "card:<slug>: lead" in ref; L526: no "never" in SKILL+ref.
- board.py reads nothing from reference.md (grep kanban/*.py).

## Release
none

## Ledger
none
