# Setup chooses which skills a project uses: design

Card: `setup-chooses-which-skills-a-project-uses`. User: "also platform has skill framework slection on beginning, and use select multiple and skills which not selected should be part of context att all".

## What the user gets
Setup lists the skill sets this project loads now: each installed plugin, Claude's built-in skills, the Anthropic skills synced from claude.ai, and the claude.ai connectors. Everything starts ticked. An unticked set leaves the context of this project, for this user, from the next session. Running setup again shows the saved choice, and ticking a set turns it back on.

## Rules
- Listed: a set that is on here, or that this project's `.claude/settings.local.json` switched off. A set the user switched off for all projects is not in this project's context, so it is not listed (listing it ticked would switch it on; unticked would break "everything starts ticked").
- Only differences are written, only to `.claude/settings.local.json`. All ticked on a first run writes nothing.
- Off writes: a plugin `enabledPlugins.<id>: false`; Anthropic skills `syncClaudeAiSkills: false`; connectors `disableClaudeAiConnectors: true`; built-in skills `disableBundledSkills: true`, `disableWorkflows: true` and the built-in plugin-authoring plugin off (see Measured).
- On removes those keys; where a lower settings file still says off (or, for a plugin, says nothing), it writes the on value.
- Refused with the file unchanged: unreadable JSON, not an object, committed to git, or a link to a file outside the project. Setup's other answers can still be saved.
- After a write the file is added to `.gitignore` unless git ignores it already.
- openKanban, the chosen framework's plugin and a chosen tool's plugin cannot be switched off (page: ticked and locked; server and command: refused).
- One framework per project stays.

## Starting context
`claude -p /context` prints Claude Code's own count, takes about 3 s, calls no model and costs nothing. "After" is previewed without writing: `--setting-sources user,project --settings <temp file with the local file as it would be>`. It is always called an estimate. No `claude`, or no number in the answer: setup says it could not measure.

## Measured (Claude Code 2.1.358, 2026-12-27)
- `/context` against real Haiku calls, connectors off: 28.2k against 30,569 tokens; the differences between settings agree (+4.0k and +3,850).
- `disableBundledSkills` alone makes the context bigger: skills 2.6k less, but the Workflow tool then carries 6.6k more instructions, because they no longer sit in its `workflow-authoring` skill. With `disableWorkflows: true` as well: 4.7k less. So the set includes the Workflow tool, and its row says so.
- `disableBundledSkills` leaves one skill, `plugin-authoring`, from a built-in plugin; `enabledPlugins` turns it off, and an id this Claude Code does not know does no harm.

## Not in this card
Single skills, single connectors, user-level MCP servers and skills in `~/.claude/skills`. One connector or MCP server is the user's `/mcp` toggle; setup says so.
