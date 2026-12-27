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
none

## Plan
1. limits.py: count UI seconds per agent from its transcript, refuse UI looks at `ui_minutes`, refuse a second short sleep in a row; tests first in test_limits.py.
2. hooks.json: a second PreToolUse group for the browser servers of agents/card-ui.md; hooks.py lets such a call go no further than the limit check.
3. Rules: card-lead (stay at 20), Lead rule for the early picture, card.md, reference.md, README.
4. Live check with a copy of the plugin, haiku.

## Step
6 Build, task 1 of 3

## Steps
none

## Done
- [x] size
- [ ] Task 1 limits.py and tests
- [ ] Task 2 hook matcher
- [ ] Task 3 rules and docs
- [ ] review
- [ ] tests
- [ ] ship

## In flight
none

## Next action
Write the failing tests in tests/test_limits.py, then limits.py.

## Decisions
- my call (lead): the early picture is looked at by the orchestrator, not sent to the user; the orchestrator may send the agent back once with a changed direction — why: the user said the platform decides
- my call (lead): when the UI minutes are used up the agent stops checking and ships with the unproven part named in the evidence and the release notes; something seen to be broken is fixed or goes back to Doing, never shipped as unproven — why: that is the user's own rule in the ocean project (2026-12-25), without the part that asks the user to test

- my call: UI time is the run time of a recognised call plus at most 30 s of the agent's reaction to it, over all agents of the card — why: the rest of the gap is writing the next command or code
- my call: a call that builds and looks in one command is not counted but is refused when the minutes are used up — why: building does not count, and the two parts cannot be told apart in the log
- my call: scripts outside the repository are read for look commands; the project's own scripts are not — why: ocean's checks ran in throwaway scripts, and a project's test run must not be disturbed
- my call: the second plain sleep in a row is refused, a loop never is — why: measured in ocean, 221 pure waits read 19M tokens; runs of three or more were only 5

## Open findings
none

## Tests
none

## External state
none

## Notes
- Measured on ocean's mini-app-bar-shrinks: about 25M of the card agent's 37M tokens came after the first version and its review fixes were built, in checking; over two cards 87 pictures were opened and 84 mostly waiting calls read about 10M.
- The user's rule in ocean's CLAUDE.md: UI checks 5 minutes in all, a hard limit; it counts looking, filming and measuring over every feature and device, repeats included; building the app does not count; plan the check first, the one or two things most likely to break, on a real page, in one script.
- v0.88.0 known limit: MCP browser tools are not in the hook's matcher, so a browser agent is stopped only at its next hooked call. This card should close that if the matcher can take the browser servers agents/card-ui.md names without slowing other tools.
- A wait costs one call when the command runs in the background and the agent is woken at its end, or when one foreground command waits inside itself (at most 10 minutes); many short sleeps each re-read the whole context.
- A review of the v0.88.0 code written after its own review is running; its findings reach this card at the fix stage if they are small.
- QA accident of the last card: test agents whose plugin was loaded from this repo's worktree took this repo for their project and committed on main. Load the plugin from a copy outside the repo and check `git log main` afterwards.

## Release
none

## Ledger
none
