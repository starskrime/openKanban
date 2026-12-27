# Scratchpad: Setup chooses which skills a project uses

## Card
user: "also platform has skill framework slection on beginning, and use select multiple and skills which not selected should be part of context att all" (asked 2026-12-27). Size: project. Risk: writes the user's own .claude/settings.local.json. Spec: `docs/superpowers/specs/2026-12-27-setup-skill-sets-design.md`. Plan: `docs/superpowers/plans/2026-12-27-setup-skill-sets.md`.

## Prompt
In /kanban setup, terminal and browser, let the user select several of the skill sets found on the machine (plugins, Claude's built-in skills, the anthropic-skills group, claude.ai connectors); what is not selected must not be in the project's context at all (read from the words: should NOT be part of context). openKanban and the chosen framework always stay. Write the choice to .claude/settings.local.json (enabledPlugins, disableBundledSkills, syncClaudeAiSkills, disableClaudeAiConnectors), keeping its other keys. Check: a new session lists only the selected sets, and setup shows the starting context before and after. Open question for the user: one framework per project, or several.

## Branch
feat/setup-chooses-which-skills-a-project-uses

## Worktree
.claude/worktrees/setup-chooses-which-skills-a-project-uses

## Head
none

## Step
6 Build, task 1 of 3

## Steps
none

## Done
- [x] size
- [ ] Task 1 find, save and measure
- [ ] Task 2 setup page
- [ ] Task 3 terminal setup and docs
- [ ] review
- [ ] tests
- [ ] ship

## In flight
none

## Next action
Task 1 of the plan: write tests/test_skillsets.py first.

## Decisions
- my call (lead): the words "should be part of context att all" mean should NOT be part of it — why: the user asked in the same talk why agents carry skills they do not need; told so twice, no correction so far
- my call (lead): one framework per project stays, everything else is multi-select — why: two frameworks would give the card agent conflicting steps; the user was asked and has not answered, so say it in the release notes
- my call: list only sets that are on here or that settings.local.json switched off — why: a plugin the user switched off everywhere is not in the context, and ticking it by default would switch it on
- my call: measure with `claude -p /context` and always call it an estimate — why: free, 3 s, no model call; its differences match real Haiku calls (+4.0k against +3,850), its total is about 2k low
- my call: "built-in skills" off also writes disableWorkflows and switches off the built-in plugin-authoring plugin — why: disableBundledSkills alone made the start 3,850 tokens BIGGER (the Workflow tool loads its long instructions in place of its skill) and left one skill listed; the row names the Workflow tool
- my call: the terminal asks what to leave OUT, not what to keep — why: a terminal question cannot start with everything ticked, so an empty answer must switch nothing off
- my call: not on the board's Configuration page — why: the card says setup; that page already sends installs there
- my call: refuse when settings.local.json is committed or links outside the project — why: writing it would change other people's or other projects' settings

## Open findings
none

## Tests
none

## External state
none

## Notes
- Tested 2026-12-27 with Claude Code 2.1.358, Haiku, fresh main sessions in throwaway folders; baseline 62 skills listed, 333 extra tool names, 39.6k starting tokens:
  - `enabledPlugins: {"<plugin>@<marketplace>": false}` (project settings.json, and settings.local.json): the plugin's skills and its hook text are gone.
  - `disableBundledSkills: true`: 15 of 17 bundled skills gone.
  - `syncClaudeAiSkills: false`: all 15 anthropic-skills gone; tested in settings.local.json; the docs say a committed .claude/settings.json cannot set it.
  - `disableClaudeAiConnectors: true`: all claude.ai connector tools gone.
  - `skillOverrides: {"<name>": "off"}`: worked for a bundled skill (dataviz) and an anthropic one (pptx; two spellings were set, `pptx` and `anthropic-skills:pptx`, so which one worked is not known); no effect on a plugin skill.
  - all of these together in settings.local.json: 8 skills listed, 245 tool names, 29.8k tokens.
- One connector alone, or a user-level MCP server, cannot be turned off from a settings file in the project: that is the user's `/mcp` toggle. Say so, do not write ~/.claude.json.
- settings.local.json is personal: keep it out of git (add it to the ignore lines if the project does not ignore it), keep its other keys, and leave an unreadable one unchanged.
- Turning a set back on must work when setup runs again: remove or flip only the keys setup wrote.
- ponytail is offered as a setup tool and superpowers as the framework: a chosen one must never be switched off by the skills question.
- v0.86.0 took the skills list out of card agents, so this card is about the main session and other agents.
- The installed plugin is 0.84.2: a live check of this change needs --plugin-dir on the worktree.

## Release
none

## Ledger
none
