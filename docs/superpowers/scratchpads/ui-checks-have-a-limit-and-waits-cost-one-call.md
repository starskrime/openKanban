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
940b66273257174a63dde97fa25b68d1b4fbbd3d

## Plan
1. limits.py: count UI seconds per agent from its transcript, refuse UI looks at `ui_minutes`, refuse a second short sleep in a row; tests first in test_limits.py.
2. hooks.json: a second PreToolUse group for the browser servers of agents/card-ui.md; hooks.py lets such a call go no further than the limit check.
3. Rules: card-lead (stay at 20), Lead rule for the early picture, card.md, reference.md, README.
4. Live check with a copy of the plugin, haiku.

## Step
7 QA: done, not shipped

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
- [x] review, two reports, seven fixes asked for
- [x] fixes 1 to 7 — 8fe2983 (head before them: 84d3acd)
- [x] fix 8, found in live QA: rows of the agent's log that repeat old calls were read as new calls — 940b662
- [x] QA, see Evidence and Notes
- [ ] ship

## In flight
none

## Next action
ship after the lead's check of the fixes

## Decisions
- my call (lead): the early picture is looked at by the orchestrator, not sent to the user; the orchestrator may send the agent back once with a changed direction — why: the user said the platform decides
- my call (lead): when the UI minutes are used up the agent stops checking and ships with the unproven part named in the evidence and the release notes; something seen to be broken is fixed or goes back to Doing, never shipped as unproven — why: that is the user's own rule in the ocean project (2026-12-25), without the part that asks the user to test

- my call: UI time is the run time of a recognised call plus at most 30 s of the agent's reaction to it, over all agents of the card — why: the rest of the gap is writing the next command or code
- my call: a call that builds and looks in one command is not counted but is refused when the minutes are used up — why: building does not count, and the two parts cannot be told apart in the log
- my call: scripts outside the repository are read for look commands; the project's own scripts are not — why: ocean's checks ran in throwaway scripts, and a project's test run must not be disturbed
- my call: the second plain sleep in a row is refused, a loop never is — why: measured in ocean, 221 pure waits read 19M tokens; runs of three or more were only 5
- my call: the slot comes back in `pick`, when it first sees the held card over its limit with no direction left — why: `forget` runs there too, so it happens once; a card held for another reason gives none
- my call: the Lead commits a stopped worktree's files, code only names them — why: code cannot tell a secret file
- my call: Python or node text inside a command that only edits files and starts no browser is no look, even if it names one — why: the replay on old logs showed scratchpad saves counted as looks
- my call: a "Not proven" proof gets an open box, and it does not block the ship — why: the ship gate reads the evidence's state file, not the boxes
- my call: at the third stuck verdict the Lead does what it does at a third limit stop, on HOLD with `HOLD: stuck 3 times in <phase>.` — why: one way for both; a `--cards` run does not get this slot back

## Open findings
none

## Tests
`python3 skills/kanban/board.py selftest limits watch archive git gates`: "board.py: selftest passed (archive gates git limits watch)" on 940b662. paths, parallel and scrum passed on earlier code of this fix round. Each code fix was red first. The `git` group was red on this branch before the fixes (a forbidden word in card.md) and is green now. The full suite was not run: release.sh runs it.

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
- QA live, on throwaway projects outside this repo, haiku, plugin copy, ui_minutes 1. UI card on 8fe2983 with the real playwright server: 7 browser calls ran, at 1.2 of 1 minutes the next two were refused; after that the unit tests, board.py and git commit passed, the agent wrote both items as "Not proven" and asked nothing. Its Release text did say "Waits on: a UI look".
- On 940b662: a non-UI card agent built and committed with no refusal by the limits; a project without a board used the browser for 90 s and slept three times in a row, nothing refused; an Explore helper read and ran tests, nothing refused.
- Not run live: 940b662 on a UI card (its counter was replayed on the live run's log: the same 74.6 s); a second short sleep since the fixes (live before them, unit test now); a third stuck verdict; the early picture.
- Hook time, median of 25 calls: 0.087 s on the branch, 0.085 s on main.
- Replay of the look check on 81,099 old Bash calls: 121 more looks found, 4 no longer found, two of those real ones (a just-written node script with its own helper).
- Limits left: text that only prints a look command may count, `bash -n script` counts, and a just-written script that uses its own helper and writes files may be missed.
- Outside this card: Lead rule 12's second "Autocompact is thrashing" may still end in "Waits on you: split".
- main here has only this card's commits after QA.

## Evidence

- Tests: `python3 skills/kanban/board.py selftest limits watch archive git gates` -> board.py: selftest passed (archive gates git limits watch) (on 940b662)
- Diff: 16 files changed, 414 insertions(+), 52 deletions(-)
- Commits: 940b662 fix(limits): count only the agent's own rows of its log; 8fe2983 fix(limits): looks inside here-documents, inline code and just-written scripts count; browser clicks are no loop; the platform decides on a stuck card; 84d3acd The third stop goes on by itself, and a ship is never reported as over its limit; b6c0c7b Rules: UI checks, one waiting call, and the early picture the Lead looks at; 9a767b0 UI checks stop at limits.ui_minutes, and a second short sleep in a row is sent to one waiting call
- Open findings: none
- Note: branch not rebased on main
- [x] after limits.ui_minutes (5 by default, 0 is none) a card agent's next browser, screenshot or simulator look is refused with the way on, asking nobody, while tests, builds and git pass — live with ui_minutes 1 and a real browser: refused at 1.2 of 1 minutes, then unit tests and git commit passed and the agent asked nothing; screenshot and simulator commands, builds, the default 5 and 0 are shown by the limits tests
- [x] a second short sleep in a row is refused with the way to wait in one call, and a waiting loop passes — seen live before the fixes; on the final code by the limits tests, with an edit between two sleeps passing
- [ ] on a card marked UI yes the agent reports one early picture, which the Lead looks at before the review and may turn the direction once — Not proven: the rule is in the texts of the card agent and the Lead, but no live run showed them following it, and code does not enforce it

## Retro

- Slowed us: a live run with a real agent log showed rows the unit tests did not have, and two QA runs were lost to my own incomplete test boards
- Fix waves: 1 after review, plus one fix from live QA
- Open findings at ship: none

## Release
This version replaces v0.88.0.
- UI checks have a limit: 5 minutes for each card, all agents, pictures and repeats together. Then the next browser, screenshot or simulator look is refused. The agent does not ask you: it goes on and names what it did not get to see. Tests, builds and git still run.
- Change it with `limits.ui_minutes` in `.claude/kanban.json`; 0 is no limit.
- What code still does not see: checks that run in the background, checks inside the project's own scripts and tests, and some scripts that use their own helper file. One long script can run over, since only the next look is refused. A command that builds and looks is not counted, only refused once the minutes are used up.
- Waiting costs one call: a second short sleep in a row is refused, and the message shows how to wait in one command. A loop that waits passes.
- On a card marked `UI: yes` the agent reports one early picture. The Lead looks at it before the review and may change the direction once. This is a rule for the agents; code does not enforce it.
- A card that is stuck three times no longer waits for you: the Lead gives it a new direction. This too is a rule.
- "Not proven" items now have an open box in the evidence.
- Fixes to v0.88.0: a card that is shipping is not reported as over its limit; a `--cards` run gets its slot back when a card stops for the third time; the third stop names uncommitted files so they are saved; saving with `SHA=$(git ...)` is allowed at a limit.

## Ledger
none
