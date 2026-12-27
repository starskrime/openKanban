# Scratchpad: Card agents get only the skills the orchestrator names

## Card line

- **Card agents get only the skills the orchestrator names** (asked 2026-12-27) — user: "why subagents which openKanban creates has this skills ? only skills hat is needed to subagent will be drived by orchesrator agent to subagent.". Size: small. Phase: qa. Risk: changes the tools of the agent that ships cards. Scratchpad: `docs/superpowers/scratchpads/card-agents-get-only-the-skills-the-orchestrator-names.md`. Branch: `feat/card-agents-get-only-the-skills-the-orchestrator-names`.
  Accept: a card agent lists no installed skills and starts with less than half of today's context; `board.py brief <slug>` names the skill files for the card's framework and stage, plus any the Lead adds, and the agent reads them without the Skill tool; a card marked `UI: yes.` gets an agent that opens a page in a browser
  Prompt: Give openkanban:card a tools allowlist without the Skill tool, so installed skills are not listed in its context; board.py brief names the file paths of the skills the orchestrator picks for that card, plus one or two marked only if needed, and the agent reads those. Keep the card-lead preload and the browser tools a UI card needs for QA. Check: measure the agent's starting context before and after, and take one real card from start to ship. Measured 2026-12-27 on Haiku in a bare test: 27.9k before, 9.3k after.

## Card

user: "why subagents which openKanban creates has this skills ? only skills hat is needed to subagent will be drived by orchesrator agent to subagent." (asked 2026-12-27). Size: ?. Spec and plan: none yet.

## Prompt

Give openkanban:card a tools allowlist without the Skill tool, so installed skills are not listed in its context; board.py brief names the file paths of the skills the orchestrator picks for that card, plus one or two marked only if needed, and the agent reads those. Keep the card-lead preload and the browser tools a UI card needs for QA. Check: measure the agent's starting context before and after, and take one real card from start to ship. Measured 2026-12-27 on Haiku in a bare test: 27.9k before, 9.3k after.

## Steps

none

## Done

- [x] size
- [x] build — 5c0bcbc
- [x] review: both reports in, all three findings fixed in one round — 6ea2bc2
- [x] tests: archive and paths — 6ea2bc2
- [x] QA: one throwaway card from size to ship with this branch's plugin
- [ ] ship

## Decisions

- the lead proposed this design on 2026-12-27 and the user said to add it as a card: a fixed tools list without Skill, skill file paths in the brief, one or two marked only if needed, browser tools only for UI cards (probably a second agent definition, since tools are fixed in the agent file)
- my call: small, one build, plan below instead of a spec — why: the design was settled with the user's OK at intake; most files are one-line text changes
- my call: Risk set — why: it changes what the agent that ships cards can do
- my call: `UI: yes.` on the card (written while sizing) selects `openkanban:card-ui` — why: tools are fixed per agent file, and only sizing knows whether an Accept item needs a browser
- my call: defaults by framework and stage come from board.py, the Lead adds others with `--skill <name>` — why: the brief decides, and no agent has to search
- Plan: (1) skill_path and the Skills block in the brief, step brief too; (2) agents/card.md tools list, agents/card-ui.md, hooks that match both; (3) card-lead, implementer, card.md, flows, reference, SKILL.md, README; (4) selftest groups archive_steps, git_safety, watch; (5) live check with haiku

## Open findings

none (all three fixed: `brief` without a slug prints the usage, `UI: yes.` on its own line counts, the dead regex group is gone)

## Tests

`python3 skills/kanban/board.py selftest archive` -> selftest passed (archive); `selftest paths` -> selftest passed (paths); on 6ea2bc2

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
- Live probes 2026-12-27, Haiku, throwaway folders, --plugin-dir: agent's first request 23,872 tokens with 62 skills listed (main), 10,010 and none listed (openkanban:card on the branch), 10,215 and none listed (openkanban:card-ui, which loaded Playwright with ToolSearch and read a page's script-made heading). The card probe Read superpowers' test-driven-development by path. Skill files read later add to this.
- Not tried live: a whole card from size to ship, Spec Kit and BMAD projects (path lookup is covered by selftest archive only), Claude in Chrome and the desktop browser (only Playwright was tried).
- card-ui's tools name seven browser servers; a browser server under another name is not available to it.

- QA run 2026-12-27: throwaway repo with a local bare origin, headless Sonnet, --plugin-dir on this worktree (0.85.0, the only openkanban loaded). card-ui, reviewer, card-ui; v0.1.0 tagged on the bare origin, main equals origin, no worktree left; no fix round, 0 permission denials.
- In that run the Lead wrote `UI: yes.` before the first brief, so both stages were card-ui; a change from card to card-ui between stages is covered by selftest archive only.
- Start tokens in one folder, same prompt, main against branch: Opus with the connectors 23,958 -> 11,662 (49%); Haiku 25,641 -> 11,689 (46%); Sonnet without connectors 21,466 -> 11,668 (54%, so not under half on a setup without connectors). card-ui with its real brief started at 13,300 and 13,885.

## Evidence

- Tests: `python3 skills/kanban/board.py selftest archive paths` -> board.py: selftest passed (archive); board.py: selftest passed (paths) (on 6ea2bc2)
- Diff: 23 files changed, 226 insertions(+), 49 deletions(-)
- Commits: 6ea2bc2 fix: brief without a slug prints the usage; UI: yes on its own line counts; drop a dead regex group; 06e9f04 Card agents get only the skill files their brief names; card-ui adds a browser
- Open findings: none (all three fixed: `brief` without a slug prints the usage, `UI: yes.` on its own line counts, the dead regex group is gone)
- Note: branch not rebased on main
- [x] a card agent lists no installed skills and starts with less than half of today's context — started the agent from main and from this branch in one folder with the connectors on: Opus 23,958 tokens and 62 skills listed before, 11,662 and none after (49%); without connectors it is 54% (Sonnet 21,466 to 11,668)
- [x] `board.py brief <slug>` names the skill files for the card's framework and stage, plus any the Lead adds, and the agent reads them without the Skill tool — a throwaway card went from size to ship on this branch: the transcripts show the agents Read implementer and test-driven-development to build, implementer and verification-before-completion to ship, all from the brief's paths, with no Skill call and no skills listed; --skill was tried in selftest archive, not in that run
- [x] a card marked `UI: yes.` gets an agent that opens a page in a browser — in the same run the QA stage went to openkanban:card-ui, which loaded Playwright with ToolSearch, opened the served page headless and saw "3 items" under the heading, then "4 items" on a 4-item copy; the other browsers were not tried

## Retro

- Slowed us: Review found a crash in the brief command and a UI mark that was not seen on its own line; the full throwaway run passed the first time
- Fix waves: 0
- Open findings at ship: none (all three fixed: `brief` without a slug prints the usage, `UI: yes.` on its own line counts, the dead regex group is gone)
Lesson candidate: Measure a context saving in the user's real setup, connectors on: a stripped test folder gives a different share

## Release

- Card agents start with about half the context: they no longer see your installed skills. Their brief names, by file path, the few skill files the card needs (`board.py brief <slug> --skill <name>` adds one).
- Card agents no longer have the Skill tool, and no connected (MCP) tools such as mail, calendar or docs. The only exception: a card marked `UI: yes.` goes to the new `openkanban:card-ui` agent, which also has these browsers: Claude in Chrome, the Claude desktop browser, Playwright, Chrome DevTools and Puppeteer.
- To get this, update the plugin and run `/reload-plugins`.
