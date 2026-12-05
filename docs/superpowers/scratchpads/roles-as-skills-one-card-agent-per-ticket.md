# Scratchpad: Roles as skills, one card agent per ticket

## Card
user (asked 2026-12-05): "now we need have skill with tha same dexcibtion and loop. we are creating our own version which is openKanban. and this is all with skill no sub agent if and each phase compacting before swithing to new pahes o f sdlc. think about and create proper plan". Size: project. Spec: `docs/superpowers/specs/2026-12-05-roles-as-skills-design.md` (approved by the user in plan mode). Plan: none yet.

## Prompt
Replace the card lead's role subagents with role skills (card-lead, implementer, reviewer, final-reviewer, researcher, optimizer), each carrying its agreed Character and 5-7 sentence description; the main session orchestrates and dispatches one kanban:card agent per ticket that works the whole SDLC through those skills with no nested subagents, compacting by size (autoCompactWindow 100000) with the scratchpad carrying state; follow the approved spec.

## Branch
none

## Worktree
none

## Head
none

## Step
3 Size (sized project by the lead; spec approved)

## Steps
none

## Done
- [ ] plan
- [ ] build
- [ ] review
- [ ] tests
- [ ] ship

## In flight
none

## Next action
Write the plan from the spec, make the worktree, build.

## Decisions
- user decisions (chat, 2026-12-05): replace /kanban, no second system; main session orchestrates, one subagent per ticket works the whole SDLC; no nested subagents; compaction by size inside the card agent, not per phase (Claude Code cannot force a subagent to compact at a phase boundary).
- my call: Scrum additions (Goal line, run goal, run review, run retro) are a separate follow-up card — why: keep this a pure restructure.

## Open findings
none

## Tests
none

## External state
none

## Notes
- Agent-file frontmatter fields (model, disallowedTools, skills, autoCompactWindow, hooks, maxTurns) per the mod API AgentSpec ("every field an agent file may carry"); autoCompactWindow in an agents/*.md file is unverified — fallback $.agent.register in hooks/register.tsx.
- Skills cannot run /compact; PreCompact hook stdout becomes compaction instructions; SessionStart(compact) runs board.py recall.
- This repo is the plugin source: edit here, not the plugin cache.

## Release
none
