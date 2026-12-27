# Scratchpad: Setup chooses which skills a project uses

## Card line

- **Setup chooses which skills a project uses** (asked 2026-12-27) — user: "also platform has skill framework slection on beginning, and use select multiple and skills which not selected should be part of context att all". Size: project. Risk: writes the user's own Claude Code settings file (.claude/settings.local.json). Phase: qa. Spec: `docs/superpowers/specs/2026-12-27-setup-skill-sets-design.md`. Plan: `docs/superpowers/plans/2026-12-27-setup-skill-sets.md`. After: `Card agents get only the skills the orchestrator names`. Scratchpad: `docs/superpowers/scratchpads/setup-chooses-which-skills-a-project-uses.md`. Branch: `feat/setup-chooses-which-skills-a-project-uses`.
  Prompt: In /kanban setup, terminal and browser, let the user select several of the skill sets found on the machine (plugins, Claude's built-in skills, the anthropic-skills group, claude.ai connectors); what is not selected must not be in the project's context at all (read from the words: should NOT be part of context). openKanban and the chosen framework always stay. Write the choice to .claude/settings.local.json (enabledPlugins, disableBundledSkills, syncClaudeAiSkills, disableClaudeAiConnectors), keeping its other keys. Check: a new session lists only the selected sets, and setup shows the starting context before and after. Open question for the user: one framework per project, or several.
  Accept: /kanban setup, in the terminal and on the browser page, lists the skill sets installed here, all ticked on a first run, each with what unticking removes, and never lets openKanban, the chosen framework or a chosen tool be switched off; after unticking sets a new session in that project lists none of them, the other keys of .claude/settings.local.json are kept and git ignores the file, and running setup again shows the choice and turns a set back on; setup shows the starting context before and after, called an estimate, or says it could not measure it

## Card

user: "also platform has skill framework slection on beginning, and use select multiple and skills which not selected should be part of context att all" (asked 2026-12-27). Size: project. Risk: writes the user's own .claude/settings.local.json. Spec: `docs/superpowers/specs/2026-12-27-setup-skill-sets-design.md`. Plan: `docs/superpowers/plans/2026-12-27-setup-skill-sets.md`.

## Prompt

In /kanban setup, terminal and browser, let the user select several of the skill sets found on the machine (plugins, Claude's built-in skills, the anthropic-skills group, claude.ai connectors); what is not selected must not be in the project's context at all (read from the words: should NOT be part of context). openKanban and the chosen framework always stay. Write the choice to .claude/settings.local.json (enabledPlugins, disableBundledSkills, syncClaudeAiSkills, disableClaudeAiConnectors), keeping its other keys. Check: a new session lists only the selected sets, and setup shows the starting context before and after. Open question for the user: one framework per project, or several.

## Steps

none

## Done

- [x] size
- [x] Task 1 find, save and measure
- [x] Task 2 setup page
- [x] Task 3 terminal setup and docs
- [x] review, one fix round — c252859
- [x] tests
- [ ] ship

## Decisions

- my call (lead): the words "should be part of context att all" mean should NOT be part of it — why: the user asked in the same talk why agents carry skills they do not need; told so twice, no correction so far
- my call (lead): one framework per project stays, everything else is multi-select — why: two frameworks would give the card agent conflicting steps; the user was asked and has not answered, so say it in the release notes
- my call: list only sets that are on here or that settings.local.json switched off — why: a plugin the user switched off everywhere is not in the context, and ticking it by default would switch it on
- my call: measure with `claude -p /context` and always call it an estimate — why: free, 3 s, no model call; its differences match real Haiku calls (+4.0k against +3,850), its total is about 2k low
- my call: "built-in skills" off also writes disableWorkflows and switches off the built-in plugin-authoring plugin — why: disableBundledSkills alone made the start 3,850 tokens BIGGER (the Workflow tool loads its long instructions in place of its skill) and left one skill listed; the row names the Workflow tool
- my call: the terminal asks what to leave OUT, not what to keep — why: a terminal question cannot start with everything ticked, so an empty answer must switch nothing off
- my call: the user's own `disableWorkflows: true` is lost when the built-in set goes off and on; documented, not solved — why: settings.local.json has no place to note who wrote it
- my call: the band mod stays quiet only when `KANBAN_COUNTING=1`, not in every non-interactive session — why: the desktop app and editors may also report as non-interactive, and Start from the web board must keep working there
- my call: not on the board's Configuration page — why: the card says setup; that page already sends installs there
- my call: refuse when settings.local.json is committed or links outside the project — why: writing it would change other people's or other projects' settings
- my call: count with MCP_CONNECTION_NONBLOCKING=0 — why: without it 3 of 12 counts came before the connectors had answered (28.2k in place of 32.1k); with it 0 of 12
- my call: hooks are not switched off while counting — why: what plugins add by hooks is about 7k of the count; `/context` does not fire UserPromptSubmit, so no board event is lost

## Open findings

none (all fixed in c252859; the `disableWorkflows` limit is documented in README and a `shortcut:` comment)

## Tests

2026-12-27, branch head: `selftest skillsets board web groups paths` passed. Full suite not run (release does).
Live, throwaway folder, Claude Code 2.1.358: page at 1280 and 390 px, no console errors, no sideways scroll; three groups unticked, Save kept `permissions`; a new Haiku session listed no built-in (only the /doctor command), anthropic or connector entries and no Workflow tool; estimate 32.1k -> 19.7k; `skill-sets set` with no ids put everything back on; superpowers refused while it is the framework; a broken settings.local.json was left as it was and the rest of setup saved.

2026-12-27, fix round, c252859: `selftest skillsets web paths groups` passed; `claude plugin test .` 39 pass, 0 fail.
Event check: `/context` does not fire the `title` hook, the unread web event stays. But the count's own session loaded the band mod, which took a waiting web Start and ran `/kanban start` in it: 3 of 3 times, the event was eaten and the count came back empty. Fixed (`KANBAN_COUNTING`); after it 3 of 3 left Start and event alone and gave 32.2k.
Terminal path, throwaway folder, Haiku following setup.md 4b and 6 (answers given in the prompt, since questions cannot be asked headless; kanban.json and the project-scope install line for run 3 written by hand):
- empty answer: `skill-sets set`, no settings.local.json written, 32.1k -> 32.1k
- superpowers and built-in unticked: `enabledPlugins` superpowers false + plugin-authoring false, disableBundledSkills true, disableWorkflows true; 32.1k -> 25.1k; the new session had no superpowers skill, no built-in skill but /doctor, no Workflow tool
- Keep, with superpowers chosen and off: ran `skill-sets set claude-builtin`; the superpowers false is gone, the built-in keys stay; the new session lists superpowers again
~/.claude/settings.json has the same checksum before and after.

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
- Build: new `kanban/skillsets.py`, `tests/test_skillsets.py`; changed config.py, skills.py, cli.py, base.py, web.py, setup.html, setup.js, setup.md, README.md. CHANGELOG is for the ship phase: say one framework per project stays (user asked, not answered) and that built-in skills off also removes the Workflow tool.
- Known limits: skills in ~/.claude/skills (such as graphify) are not a set; a plugin switched off here, then uninstalled, then installed again stays off until setup runs again.

## Evidence

- Tests: `board.py selftest skillsets web paths groups; claude plugin test .` -> board.py: selftest passed (groups paths skillsets web); 39 pass, 0 fail (on c252859)
- Diff: 14 files changed, 522 insertions(+), 32 deletions(-)
- Commits: c252859 Setup: bring a chosen framework back on Keep; the token count no longer takes a web Start; 6eaf197 setup: choose the project's skill sets on the page and in the terminal; f3aa11b setup: find, save and measure a project's skill sets
- Open findings: none (all fixed in c252859; the `disableWorkflows` limit is documented in README and a `shortcut:` comment)
- Note: branch not rebased on main
- [x] /kanban setup, in the terminal and on the browser page, lists the skill sets installed here, all ticked on a first run, each with what unticking removes, and never lets openKanban, the chosen framework or a chosen tool be switched off — skill-sets listed 9 installed sets, all on, each with what unticking removes, and Haiku following setup.md 4b/6 with an empty answer wrote nothing (I gave the answers in the prompt: questions cannot be asked headless); the browser page showed the same list at 1280 and 390 px in the build phase and is unchanged since; superpowers was refused while it is the framework (build phase)
- [x] after unticking sets a new session in that project lists none of them, the other keys of .claude/settings.local.json are kept and git ignores the file, and running setup again shows the choice and turns a set back on — after unticking superpowers and the built-in skills a new Haiku session listed neither (only the /doctor command is left) and had no Workflow tool; claude.ai skills and connectors were checked the same way in the build phase; Keep with superpowers chosen brought it back and left the built-in skills off; setting all on left only the permissions key in settings.local.json; git ignores the file
- [x] setup shows the starting context before and after, called an estimate, or says it could not measure it — the command printed about 32.1k tokens before, about 25.1k after (Claude Code's own estimate); the message for no number was checked by the selftest only, not live

## Retro

- Slowed us: One fix round. The live check of the token count found a bug neither review saw: the count's own Claude session took a waiting web Start.
- Fix waves: 1
- Open findings at ship: none (all fixed in c252859; the `disableWorkflows` limit is documented in README and a `shortcut:` comment)
Lesson candidate: When a feature starts its own Claude session, run it once in a project with a board, an unread event and a waiting web Start.

## Release

- `/kanban setup` now asks which skill sets this project needs, in the terminal and on the browser page: your plugins, Claude's built-in skills, the skills from your claude.ai account and your claude.ai connectors. All are on at first. What you switch off is no longer loaded in this project, and setup shows the starting context before and after (Claude Code's own estimate).
- The choice is for this project and for you only (`.claude/settings.local.json`, kept out of git) and applies from the next session. Run setup again to turn a set back on. openKanban, your framework and the tools you chose always stay on.
- Switching off Claude's built-in skills also switches off the Workflow tool.
- Not offered: skills in your own `~/.claude/skills` folder. One connector or MCP server alone is switched with `/mcp`.
- A project still has one framework; the other sets can be combined freely.
