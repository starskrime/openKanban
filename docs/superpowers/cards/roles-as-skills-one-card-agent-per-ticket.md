# Scratchpad: Roles as skills, one card agent per ticket

## Card line

- **Roles as skills, one card agent per ticket** (asked 2026-12-05) — user: "now we need have skill with tha same dexcibtion and loop. we are creating our own version which is openKanban. and this is all with skill no sub agent if and each phase compacting before swithing to new pahes o f sdlc. think about and create proper plan". Size: project. Phase: build. Spec: `docs/superpowers/specs/2026-12-05-roles-as-skills-design.md`. Plan: `docs/superpowers/plans/2026-12-05-roles-as-skills.md`. Branch: feat/roles-as-skills-one-card-agent-per-ticket. Scratchpad: `docs/superpowers/scratchpads/roles-as-skills-one-card-agent-per-ticket.md`.
  Prompt: Replace the card lead's role subagents with role skills (card-lead, implementer, reviewer, final-reviewer, researcher, optimizer), each carrying its agreed Character and 5-7 sentence description; the main session orchestrates and dispatches one kanban:card agent per ticket that works the whole SDLC through those skills with no nested subagents, compacting by size (autoCompactWindow 100000) with the scratchpad carrying state; follow the approved spec.
  Accept: six role skills carry the spec's Character, description and moved rules, and the selftest checks them; /kanban dispatches one kanban:card agent per card whose definition disallows Agent, Task and Workflow and sets autoCompactWindow 100000; config, hook, brief, setup page and flows drop the role subagents while old kanban.json files still load

## Card

user (asked 2026-12-05): "now we need have skill with tha same dexcibtion and loop. we are creating our own version which is openKanban. and this is all with skill no sub agent if and each phase compacting before swithing to new pahes o f sdlc. think about and create proper plan". Size: project. Spec: `docs/superpowers/specs/2026-12-05-roles-as-skills-design.md` (approved by the user in plan mode). Plan: `docs/superpowers/plans/2026-12-05-roles-as-skills.md`.

## Prompt

Replace the card lead's role subagents with role skills (card-lead, implementer, reviewer, final-reviewer, researcher, optimizer), each carrying its agreed Character and 5-7 sentence description; the main session orchestrates and dispatches one kanban:card agent per ticket that works the whole SDLC through those skills with no nested subagents, compacting by size (autoCompactWindow 100000) with the scratchpad carrying state; follow the approved spec.

## Steps

none

## Done

- [x] plan — spec+plan checkpoint
- [x] Task 1 Role skills and the card agent — 6922d82
- [x] Task 2 reference.md and flows — 6922d82
- [x] Task 3 Code — 6922d82
- [x] Task 4 Tests and docs — 6922d82
- [x] review — final review approve; fix round 5aeb5ab (steps.py executing-plans, brief wording)
- [x] tests — 583b88a targeted groups passed
- [ ] ship

## Decisions

- user decisions (chat, 2026-12-05): replace /kanban, no second system; main session orchestrates, one subagent per ticket works the whole SDLC; no nested subagents; compaction by size inside the card agent, not per phase (Claude Code cannot force a subagent to compact at a phase boundary).
- my call: Accept line written by the card lead (three items: role skills+test; kanban:card agent def; code/config/flows drop role subagents with old kanban.json loading) — why: rule 6.
- my call: no $.agent.register fallback — why: the engine's agent schema (Claude Code 2.1.333 binary) lists autoCompactWindow (min 100000) as an agent-file field; `claude plugin validate` passes but does not check agent fields at all (a bogus field passes too).
- my call: build myself, no implement subagents; one final review subagent (risk trigger: >300 lines, security rule text) — why: rule 10, fewest agents.
- my call: Scrum additions (Goal line, run goal, run review, run retro) are a separate follow-up card — why: keep this a pure restructure.

## Open findings

- minor (kept): steps.py ROLE_OF/BRIEF_ROLES/--role and the Agent-brief reminder in steps_reminder are now dead paths; delete in a later card.
- minor (kept): test_git_safety reads the spec file by path; moving the spec breaks the git group.

## Tests

`board.py selftest git archive locks board parallel web paths gates` -> each "selftest passed" on 6922d82 (worktree).

## External state

none

## Notes

- `claude plugin validate .` on the branch: passed with warnings (pre-existing TS warnings in hooks/register*.tsx); lists agents: kanban:card and the six role skills.
- autoCompactWindow verified in the engine's agent schema (2.1.333): "Token count at which this agent compacts its own conversation when it runs as a subagent", min 100000.
- PreCompact inside a subagent: not verified; card-lead loop re-reads the scratchpad after compaction anyway.
- test_gates_metrics copied the live Board: line (pausing after this card) so the gates group failed at release; the copy now sets Board: running.
- Agent-file frontmatter fields (model, disallowedTools, skills, autoCompactWindow, hooks, maxTurns) per the mod API AgentSpec ("every field an agent file may carry"); autoCompactWindow in an agents/*.md file is unverified — fallback $.agent.register in hooks/register.tsx.
- Skills cannot run /compact; PreCompact hook stdout becomes compaction instructions; SessionStart(compact) runs board.py recall.
- This repo is the plugin source: edit here, not the plugin cache.

## Evidence

- Tests: `python3 skills/kanban/board.py selftest git archive locks board parallel web gates paths` -> board.py: selftest passed (archive board gates git locks parallel paths web) (on 583b88a)
- Diff: 33 files changed, 329 insertions(+), 215 deletions(-)
- Commits: 583b88a test: step brief no longer carries a dispatch prefix; 5aeb5ab steps: superpowers build step runs executing-plans inline; brief drops subagent wording; 22629dc Roles as skills: one kanban:card agent per card, role skills, orchestrator-only models
- Open findings: - minor (kept): steps.py ROLE_OF/BRIEF_ROLES/--role and the Agent-brief reminder in steps_reminder are now dead paths; delete in a later card. - minor (kept): test_git_safety reads the spec file by path; moving the spec breaks the git group.
- Note: branch not rebased on main
- [x] six role skills carry the spec's Character, description and moved rules, and the selftest checks them — skills/{card-lead,implementer,reviewer,final-reviewer,researcher,optimizer}/SKILL.md; test_git_safety checks Character, verbatim spec description, 1-20 one-sentence rules (git group passes; a cut description fails it)
- [x] /kanban dispatches one kanban:card agent per card whose definition disallows Agent, Task and Workflow and sets autoCompactWindow 100000 — agents/card.md + reference.md § Card lead subagent_type kanban:card; test_git_safety asserts the frontmatter; claude plugin validate lists agents: kanban:card; engine schema has autoCompactWindow (min 100000)
- [x] config, hook, brief, setup page and flows drop the role subagents while old kanban.json files still load — config.py orchestrator-only models with old keys ignored (board group test), hooks.py intake: pass removed (board/parallel tests), board.py brief <slug> (archive test), setup.js/html one selector (web group), flows invoke kanban:<role> skills

## Retro

- Slowed us: A test copied the live Board: line, so gates would have failed in release.sh; caught before ship
- Fix waves: 1
- Open findings at ship: - minor (kept): steps.py ROLE_OF/BRIEF_ROLES/--role and the Agent-brief reminder in steps_reminder are now dead paths; delete in a later card. - minor (kept): test_git_safety reads the spec file by path; moving the spec breaks the git group.
Lesson candidate: Tests that copy the live backlog.md set its Board: line to running first.

## Release

- One `kanban:card` agent per card: `/kanban` dispatches `agents/card.md` (no Agent, Task or Workflow tool; compacts at 100,000 tokens) and it works the whole card through role skills: `kanban:card-lead`, `kanban:implementer`, `kanban:reviewer`, `kanban:final-reviewer`, `kanban:researcher`; the prompt optimizer (`kanban:optimizer`) and drift check run in your session at intake.
- `models` is now one model, `orchestrator`, for your session and every card agent; older per-role keys in kanban.json still load and are ignored. The setup page and `/kanban setup` ask for one model.
- `board.py brief <slug>` prints the card agent's brief; a PreCompact hook (`board.py recall --compact-instructions`) keeps each in-flight card's Phase and scratchpad across compactions.
- Review and final review now run for every card, as skills.
