# Roles as skills, one card agent per ticket — plan

Spec: `docs/superpowers/specs/2026-12-05-roles-as-skills-design.md`. Branch `feat/roles-as-skills-one-card-agent-per-ticket`, worktree `.claude/worktrees/roles-as-skills-one-card-agent-per-ticket`.

Checked before planning:
- `claude plugin validate .` passes with `autoCompactWindow` in agents/card.md, but it does not check agent fields (a bogus field also passes). The engine's agent schema (Claude Code 2.1.333) lists `autoCompactWindow` ("token count at which this agent compacts its own conversation when it runs as a subagent", minimum 100000), so agents/card.md carries it; no `$.agent.register` fallback.
- PreCompact plain stdout is the compaction instructions.

### Task 1 Role skills and the card agent
- [ ] New `agents/card.md` (model opus, disallowedTools Agent/Task/Workflow, autoCompactWindow 100000, skills kanban:card-lead; 3-line body).
- [ ] New `skills/{card-lead,implementer,reviewer,final-reviewer,researcher,optimizer}/SKILL.md` (`user-invocable: false`): Character line, the spec's description verbatim, `## Rules` moved from skills/kanban/SKILL.md (only the lines that named subagent mechanics change). card-lead also carries the phase loop and the security rule in one line.
- [ ] skills/kanban/SKILL.md keeps Lead only under `## Role rules`, with the Lead description; Lead dispatches `kanban:card`, makes the scratchpad, runs optimizer and drift check as skills at intake, checks main/origin/tag/worktree after a ship.
Check: `board.py selftest git`.

### Task 2 reference.md and flows
- [ ] ref § Intake: optimizer and drift check are skills in the main session; `intake:` subagent goes.
- [ ] ref § Card lead: `subagent_type: kanban:card`, brief from `board.py brief <slug>`.
- [ ] flows: implement/review subagents become `kanban:<role>` skill invocations.
Check: `board.py selftest git`.

### Task 3 Code
- [ ] hooks.py: drop the `intake:` allowance.
- [ ] config.py: `models` is `orchestrator` only; older role keys in kanban.json are ignored, the file still loads.
- [ ] `board.py brief <slug>` prints the card-agent brief.
- [ ] `board.py recall --compact-instructions` and a PreCompact hook in hooks/hooks.json.
- [ ] web setup page and setup.md: one model.
Check: `board.py selftest basics locks parallel web steps` (the groups these touch).

### Task 4 Tests and docs
- [ ] test_git_safety reads the role skill files; agents/card.md check; SKILL.md word cap only.
- [ ] test_locks covers only the card-agent dispatch; intake tests flipped to "refused when paused".
- [ ] README roles and models sections.
Check: targeted groups; release.sh runs the full suite at ship.
