# Scratchpad: UI checks have a limit and waits cost one call

## Card
user: "48million token i a lot and i do nto think we had some task which can use that much token, looks like something was wrong. platform should be autonom and not ask me , it has main orchetsrator agent and model which can make a direction , go ahead" (asked 2026-12-27). Size: small. Spec and plan: ## Plan below. Second slice of the card shipped as v0.88.0.

## Prompt
Second part of the card A card cannot run away with tokens: limit UI checking to 5 minutes by default (a setting) for every project; on a UI card the orchestrator looks at one early picture before the full checks; waiting for a build or simulator costs one call instead of many. Where code cannot enforce one, say so and make it one short rule. The orchestrator decides at a limit and never asks the user.

## Branch
feat/ui-checks-have-a-limit-and-waits-cost-one-call

## Worktree
.claude/worktrees/ui-checks-have-a-limit-and-waits-cost-one-call

## Head
84d3acdc78961bc9f6e79d90a4ff55039411b130

## Plan
1. limits.py: count UI seconds per agent from its transcript, refuse UI looks at `ui_minutes`, refuse a second short sleep in a row; tests first in test_limits.py.
2. hooks.json: a second PreToolUse group for the browser servers of agents/card-ui.md; hooks.py lets such a call go no further than the limit check.
3. Rules: card-lead (stay at 20), Lead rule for the early picture, card.md, reference.md, README.
4. Live check with a copy of the plugin, haiku.

## Step
7 Review (whole branch, once)

## Steps
none

## Done
- [x] size
- [x] Task 1 limits.py and tests — 58e005c
- [x] Task 2 hook matcher — 58e005c
- [x] Task 3 rules and docs — b010e73
- [x] v0.88.0 finding 1, a ship reported as over the limit — 84d3acd: `limits.ignored` is false while the card ships; its `board.py ship` call restarts the five minutes, as it may wait for another card's ship
- [x] finding 2, a `--cards` run stops at the third stop — 84d3acd: `flow._pick` gives the stopped card's slot back once (`limits.gave_up`), and the texts put the smaller card at the top of the Backlog
- [x] finding 3, uncommitted files — 84d3acd: the third-stop message names the dirty worktree and the wip commit to make first; reference.md says it too (a rule for the Lead, not done by code)
- [x] finding 4, `SHA=$(git ...)` in a save — 84d3acd: `_plain` leaves such a value alone; the command inside is still judged
- [x] live check of the third stop, see Notes
- [ ] review
- [ ] QA
- [ ] ship

## In flight
none

## Next action
Lead: dispatch the reviewer that `board.py brief ui-checks-have-a-limit-and-waits-cost-one-call` names, on the whole branch.

## Decisions
- my call (lead): the early picture is looked at by the orchestrator, not sent to the user; the orchestrator may send the agent back once with a changed direction — why: the user said the platform decides
- my call (lead): when the UI minutes are used up the agent stops checking and ships with the unproven part named in the evidence and the release notes; something seen to be broken is fixed or goes back to Doing, never shipped as unproven — why: that is the user's own rule in the ocean project (2026-12-25), without the part that asks the user to test

- my call: UI time is the run time of a recognised call plus at most 30 s of the agent's reaction to it, over all agents of the card — why: the rest of the gap is writing the next command or code
- my call: a call that builds and looks in one command is not counted but is refused when the minutes are used up — why: building does not count, and the two parts cannot be told apart in the log
- my call: scripts outside the repository are read for look commands; the project's own scripts are not — why: ocean's checks ran in throwaway scripts, and a project's test run must not be disturbed
- my call: the second plain sleep in a row is refused, a loop never is — why: measured in ocean, 221 pure waits read 19M tokens; runs of three or more were only 5
- my call: the slot comes back in `pick`, when it first sees the held card over its limit with no direction left — why: `forget` runs there too, so it happens once; a card held for another reason gives none
- my call: the Lead commits a stopped worktree's files, code only names them — why: code cannot tell a secret file

## Open findings
none

## Tests
`python3 skills/kanban/board.py selftest limits watch parallel groups`: "board.py: selftest passed (groups limits parallel watch)" on 84d3acd, rebased on main; scrum and paths passed on the same code before the rebase. Each of the four was red first.

## External state
none

## Notes
- Measured on ocean's mini-app-bar-shrinks: about 25M of the card agent's 37M tokens came after the first version and its review fixes were built, in checking; over two cards 87 pictures were opened and 84 mostly waiting calls read about 10M.
- The user's rule in ocean's CLAUDE.md: UI checks 5 minutes in all, a hard limit; it counts looking, filming and measuring over every feature and device, repeats included; building the app does not count; plan the check first, the one or two things most likely to break, on a real page, in one script.
- v0.88.0 known limit: MCP browser tools are not in the hook's matcher, so a browser agent is stopped only at its next hooked call. This card should close that if the matcher can take the browser servers agents/card-ui.md names without slowing other tools.
- A wait costs one call when the command runs in the background and the agent is woken at its end, or when one foreground command waits inside itself (at most 10 minutes); many short sleeps each re-read the whole context.
- A review of the v0.88.0 code written after its own review is running; its findings reach this card at the fix stage if they are small.
- QA accident of the last card: test agents whose plugin was loaded from this repo's worktree took this repo for their project and committed on main. Load the plugin from a copy outside the repo and check `git log main` afterwards.

- Measured with the branch's code on ocean's logs (165 cards): 30 cards went over 5 UI minutes, 924 UI minutes in all; a second short sleep in a row would have been refused 10 times. Undercounted: many throwaway check scripts are gone now, so their runs read as no look.
- Hook time per call, median of 20: 0.069 s on the branch, 0.067 s on main.
- Live check (haiku, plugin copy outside the repo, ui_minutes 1, a stand-in MCP server named playwright): second short sleep refused, waiting loop passed; browser, picture and script passed before the minute was used, picture and browser refused after it; git and python passed. main here kept only this card's commits.
- Not seen by code: checks run in the background, checks inside the project's own scripts and tests; one long script can run over, since only the next look is refused. The early picture and its one change of direction are rules, not code.
- Live check of the third stop (haiku, plugin copy and project outside this repo, bare origin, `resume 1`, limit 6M tokens). Seeded, not lived: the card started at stop 2 with 6.1M tokens counted and uncommitted files. Run 1: wip commit, smaller card first, slot back, built and reviewed, then Blocked at ship because my fixture had no openKanban ignore lines. Run 2 (the retry, lines added): the same, and the smaller card shipped as v0.2.0 with the saved files; no question asked. main here got no foreign commit.
- Seen there, older than this card and not fixed: `board.py add --help` adds a card named "--help" (both runs). The stopped card stays on HOLD after its work has shipped.

## Release
none

## Ledger
none
