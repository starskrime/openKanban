# Scratchpad: Card agents get only the skills the orchestrator names

## Card
user: "why subagents which openKanban creates has this skills ? only skills hat is needed to subagent will be drived by orchesrator agent to subagent." (asked 2026-12-27). Size: ?. Spec and plan: none yet.

## Prompt
Give openkanban:card a tools allowlist without the Skill tool, so installed skills are not listed in its context; board.py brief names the file paths of the skills the orchestrator picks for that card, plus one or two marked only if needed, and the agent reads those. Keep the card-lead preload and the browser tools a UI card needs for QA. Check: measure the agent's starting context before and after, and take one real card from start to ship. Measured 2026-12-27 on Haiku in a bare test: 27.9k before, 9.3k after.

## Branch
feat/card-agents-get-only-the-skills-the-orchestrator-names

## Worktree
.claude/worktrees/card-agents-get-only-the-skills-the-orchestrator-names

## Head
5c0bcbc71bccde4bb85f83f90cb4cebe67404ac7

## Step

7 Review: report in

## Steps
none

## Done
- [x] size
- [x] build — 5c0bcbc
- [ ] review
- [ ] tests
- [ ] ship

## In flight
none

## Next action

Fix the findings that are real, in one round; then QA and ship.

## Decisions
- the lead proposed this design on 2026-12-27 and the user said to add it as a card: a fixed tools list without Skill, skill file paths in the brief, one or two marked only if needed, browser tools only for UI cards (probably a second agent definition, since tools are fixed in the agent file)
- my call: small, one build, plan below instead of a spec — why: the design was settled with the user's OK at intake; most files are one-line text changes
- my call: Risk set — why: it changes what the agent that ships cards can do
- my call: `UI: yes.` on the card (written while sizing) selects `openkanban:card-ui` — why: tools are fixed per agent file, and only sizing knows whether an Accept item needs a browser
- my call: defaults by framework and stage come from board.py, the Lead adds others with `--skill <name>` — why: the brief decides, and no agent has to search
- Plan: (1) skill_path and the Skills block in the brief, step brief too; (2) agents/card.md tools list, agents/card-ui.md, hooks that match both; (3) card-lead, implementer, card.md, flows, reference, SKILL.md, README; (4) selftest groups archive_steps, git_safety, watch; (5) live check with haiku

## Open findings

- Findings on the branch of "Card agents get only the skills the orchestrator names" (paths under `/Users/bakirtalibov/Desktop/claude-kanban/.claude/worktrees/card-agents-get-only-the-skills-the-orchestrator-names`):
- 1. `skills/kanban/kanban/cli.py:193`: `board.py brief` with no slug now reads `args[2]` of a one-item list. It dies with an uncaught `IndexError`, where main printed the usage text and exited 64. Fix: `args[2:3] in (["--restart"], ["--skill"])`, plus one assert that `cap(["brief"], d)[0] == 64`.
- Accept items:
- No skills listed, under half the context:** met by the builder's Haiku probe in the scratchpad (23,872 tokens and 62 skills before, 10,010 and none after). `skills/kanban/tests/test_git_safety.py` pins the tools lists.
- Brief names the skill files:** met. The tests cover framework, stage, size, project install before user install, `--skill` and an unknown name. The probe read a Superpowers skill by path.
- `UI: yes.` gets a browser:** met with Playwright only. Both hook matchers, the dispatch check and the stop check accept `card-ui`.
- Still unproven: the Prompt's "take one real card from start to ship". The scratchpad plans it for QA, so do not ship before it passes. Include a `UI: yes.` card going from the build agent to `card-ui`.
- No guard or test was lost: Agent, Task and Workflow stay off because the allowlist leaves them out. Nothing irreversible was added.
- Verdict: fix 1, then QA with the start-to-ship run.
- Not checked: I ran nothing, and I took the probe numbers from the scratchpad. Risk: card agents also lose every non-browser MCP tool, and `card-ui` sees only the seven browser server names it lists.
- Spec match is good: nothing the user asked for was dropped, and I found no lost guard, data-loss or security problem. The old `disallowedTools` test is replaced by a stricter allowlist check.
- Findings:
- 1. `skills/kanban/kanban/flow.py:337`: only an inline `UI: yes.` is seen. If an agent writes it as its own indented line, as `Accept:` is and as `review.py:25` already allows for `Risk:`, the brief names `openkanban:card`. QA then has no browser, and `card.md` step 7 tells it to just say so in the proof, so the UI item ships unchecked. Fix: also match `^\s+UI: ?yes\b` in `found.text` (multiline, ignore case), plus one assert beside the inline one in `test_archive_steps.py:670`.
- 2. `skills/kanban/kanban/skills.py`, `_project_skill`: `(?:create-|create-epics-and-)?` is dead, because `[.-]` before the name already matches `bmad-create-prd` and `create-epics-and-stories`. Fix: delete that group.
- Accept items (from the tests I read and the builder's scratchpad notes; I ran nothing):
- No skills listed, under half the context: noted live on Haiku, 23,872 tokens with 62 skills before, 10,010 with none after. Not measured on Opus.
- Brief names the skill files: covered by `selftest archive` for all four frameworks and `--skill`. One live probe read a skill by path. Spec Kit and BMAD were not tried live.
- `UI: yes.` opens a page: noted live with Playwright only, not Claude in Chrome or the desktop browser.
- Still owed before ship: the `Prompt:` check of one real card from size to ship is not done. Run it in QA in a throwaway repo with no real remote, since ship pushes. Also rerun `selftest paths` (it ran before the last `flow.py` edit) and `selftest archive` after the fixes.
- Verdict: fix 1 (finding 2 is an optional deletion), then QA with the full-card run; no second review needed.

## Tests
`python3 skills/kanban/board.py selftest git archive` -> selftest passed (archive git); `selftest watch` -> selftest passed (watch); `selftest paths` -> selftest passed (paths), run before the last flow.py edit; on 5c0bcbc or the same tree before the rebase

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

## Release
none

## Ledger
none
