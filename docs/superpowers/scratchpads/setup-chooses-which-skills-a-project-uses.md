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
6eaf197

## Step

7 Review: report in

## Steps
none

## Done
- [x] size
- [x] Task 1 find, save and measure
- [x] Task 2 setup page
- [x] Task 3 terminal setup and docs
- [ ] review
- [ ] tests
- [ ] ship

## In flight
none

## Next action

Fix the findings that are real, in one round; then QA and ship.

## Decisions
- my call (lead): the words "should be part of context att all" mean should NOT be part of it — why: the user asked in the same talk why agents carry skills they do not need; told so twice, no correction so far
- my call (lead): one framework per project stays, everything else is multi-select — why: two frameworks would give the card agent conflicting steps; the user was asked and has not answered, so say it in the release notes
- my call: list only sets that are on here or that settings.local.json switched off — why: a plugin the user switched off everywhere is not in the context, and ticking it by default would switch it on
- my call: measure with `claude -p /context` and always call it an estimate — why: free, 3 s, no model call; its differences match real Haiku calls (+4.0k against +3,850), its total is about 2k low
- my call: "built-in skills" off also writes disableWorkflows and switches off the built-in plugin-authoring plugin — why: disableBundledSkills alone made the start 3,850 tokens BIGGER (the Workflow tool loads its long instructions in place of its skill) and left one skill listed; the row names the Workflow tool
- my call: the terminal asks what to leave OUT, not what to keep — why: a terminal question cannot start with everything ticked, so an empty answer must switch nothing off
- my call: not on the board's Configuration page — why: the card says setup; that page already sends installs there
- my call: refuse when settings.local.json is committed or links outside the project — why: writing it would change other people's or other projects' settings
- my call: count with MCP_CONNECTION_NONBLOCKING=0 — why: without it 3 of 12 counts came before the connectors had answered (28.2k in place of 32.1k); with it 0 of 12
- my call: hooks are not switched off while counting — why: what plugins add by hooks is about 7k of the count; `/context` does not fire UserPromptSubmit, so no board event is lost

## Open findings

- `skills/kanban/setup.md:21` (Accept item broken, terminal path): Superpowers or ponytail was unticked in an earlier setup, and is now chosen as the framework or tool. The user takes the recommended "Keep all as they are", so step 6 (`:39`) never runs `skill-sets set`. The `false` in `settings.local.json` overrides the project-scope install, and the chosen framework stays off. The browser path is right, because Save always switches it on. Fix: in 4b, if the chosen framework or tool is listed with `on: false`, always run `skill-sets set` in step 6; on "keep", pass the ids of the other sets that are off now.
- `skills/kanban/setup.md:21` with `skills/kanban/kanban/cli.py:274`: 4b says "If it exits 1, show its message and skip". `skill-sets` has no `except BoardError`, so `main` (`cli.py:455`) prints `board.py: ...` and returns 2. With a broken, committed or linked `settings.local.json`, the documented skip does not match. Fix: write "exits non-zero" in 4b.
- Minor, `skills/kanban/web/setup.js:231`: the count starts 800 ms after a tick and takes about 3 s. A user who saves sooner never sees before and after, or "could not measure", because Save hides the form and ends the server. Fix: have `setup.md` step 0 say to type `/context` in a new session if the page showed no count.
- Minor, `skills/kanban/kanban/skillsets.py` `planned()`: if the user had already set `disableWorkflows: true`, switching the built-in set off and on again deletes it. Fix: say so in the README, or accept it.
- Rest of the branch: scope matches the user's words, and I found no guard or test removed. Refusals happen before any write, and the page and server both lock openKanban, the framework and chosen tools.
- Unproven by tests: the terminal questions (prose only), the `bmad` prefix lock, and "a new session lists none", which rests on the builder's live run.
- Not checked: I ran nothing. `starting_context` starts a real `claude -p` in the project. If `/context` fires `UserPromptSubmit`, our `title` hook would consume unread web-board events (`cards.py:64`), so check that once on a project with a board.
- Verdict: changes needed. Fix the first two (both in `/Users/bakirtalibov/Desktop/claude-kanban/.claude/worktrees/setup-chooses-which-skills-a-project-uses/skills/kanban/setup.md`); the minors are optional. No second review needed.
- Accept 1 broken (terminal):** in `/Users/bakirtalibov/Desktop/claude-kanban/.claude/worktrees/setup-chooses-which-skills-a-project-uses/skills/kanban/setup.md:21,39`, "Keep all skill sets as they are" never runs `skill-sets set`.
- Failure:** Superpowers or ponytail was unticked earlier. The user re-runs setup, picks it as framework or tool, then answers Keep. `enabledPlugins.<id>: false` stays in `settings.local.json` and overrides the project-scope install, so the chosen framework stays off. The browser page handles this case correctly.
- Fix:** in 4b and 6, if the chosen framework or a chosen tool is `on: false`, also run `skill-sets set` on Keep, with the other sets that are off now and `--keep` per tool.
- Minor, `setup.md:21`:** it says "If it exits 1, show its message and skip", but `skill_sets_command` raises `BoardError`, and `cli.py:457` returns 2 for that. A broken or committed `settings.local.json` misses the skip rule. Fix: say "exits non-zero".
- Minor, `skills/kanban/kanban/skillsets.py` (`planned`):** if the user already had their own `disableWorkflows: true`, switching the built-in set off and on again deletes it, and the Workflow tool returns. Fix: say so in a `shortcut:` comment, or remove that key only if setup wrote it.
- Accept items 2 and 3 hold in the code, and `test_skillsets.py` covers kept keys, git ignore, choice shown again, turning back on, refusals, and measured or not measured. "A new session lists none of them" rests only on the builder's live run. The terminal question flow has no recorded check. No guard or test was removed, and I found nothing unasked-for or irreversible.
- Verdict: changes needed (the first finding; the other two are small and can go in the same edit).
- Not checked: I ran no tests, and I did not confirm how Claude Code itself treats these settings keys.

## Tests
2026-12-27, branch head: `selftest skillsets board web groups paths` passed. Full suite not run (release does).
Live, throwaway folder, Claude Code 2.1.358: page at 1280 and 390 px, no console errors, no sideways scroll; three groups unticked, Save kept `permissions`; a new Haiku session listed no built-in (only the /doctor command), anthropic or connector entries and no Workflow tool; estimate 32.1k -> 19.7k; `skill-sets set` with no ids put everything back on; superpowers refused while it is the framework; a broken settings.local.json was left as it was and the rest of setup saved.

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

## Release
none

## Ledger
none
