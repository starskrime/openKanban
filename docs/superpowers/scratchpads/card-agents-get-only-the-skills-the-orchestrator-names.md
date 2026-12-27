# Scratchpad: Card agents get only the skills the orchestrator names

## Card
user: "why subagents which openKanban creates has this skills ? only skills hat is needed to subagent will be drived by orchesrator agent to subagent." (asked 2026-12-27). Size: ?. Spec and plan: none yet.

## Prompt
Give openkanban:card a tools allowlist without the Skill tool, so installed skills are not listed in its context; board.py brief names the file paths of the skills the orchestrator picks for that card, plus one or two marked only if needed, and the agent reads those. Keep the card-lead preload and the browser tools a UI card needs for QA. Check: measure the agent's starting context before and after, and take one real card from start to ship. Measured 2026-12-27 on Haiku in a bare test: 27.9k before, 9.3k after.

## Branch
none

## Worktree
none

## Head
none

## Step
3 Size

## Steps
none

## Done
- [ ] size
- [ ] build
- [ ] review
- [ ] tests
- [ ] ship

## In flight
none

## Next action
Read agents/card.md, the brief code in skills/kanban/kanban/steps.py and skills/card-lead/SKILL.md, then size the card.

## Decisions
- the lead proposed this design on 2026-12-27 and the user said to add it as a card: a fixed tools list without Skill, skill file paths in the brief, one or two marked only if needed, browser tools only for UI cards (probably a second agent definition, since tools are fixed in the agent file)

## Open findings
none

## Tests
none

## External state
none

## Notes
- Why it happens: agents/card.md has only disallowedTools (Agent, Task, Workflow), so the agent inherits every other tool, Skill included, and Claude Code then lists all installed skills.
- Measured 2026-12-27, Haiku, bare folder, agent with card-lead preloaded: today's definition 27.9k starting tokens and 62 skills listed; `tools: Bash, Read, Edit, Write, Grep, Glob` 9.3k and 0 listed; the same plus ToolSearch and one connector (`mcp__<server>__*`) 10.0k and 0 listed.
- `skills:` preload still loads when Skill is not in `tools`. The agent read superpowers' test-driven-development SKILL.md by path.
- A real ocean card agent (Opus) started at 38,625 tokens: about 10.5k skills list, 11.4k tool definitions, 4.6k names of other tools.
- Text that says invoke a skill or role skill (card-lead rule 11 and Loop, card.md, the flows, implementer rule 2, the brief in steps.py) must work without the Skill tool: name file paths to read. The superpowers cache folder has its version in the path, so resolve paths when the brief is made.
- Superpowers' and ponytail's hook text can reach subagents too; check that it does not send the agent looking for the Skill tool.
- The held card "Fewer tools for the card agent" was parked because QA needs the browser; do not lose browser tools for UI cards.
- The installed plugin is 0.84.2 and the repo 0.85.0: a live check of this change needs --plugin-dir on the worktree.

## Release
none

## Ledger
none
