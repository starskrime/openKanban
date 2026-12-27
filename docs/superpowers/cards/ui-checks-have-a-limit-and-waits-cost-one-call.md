# Scratchpad: UI checks have a limit and waits cost one call

## Card line

- **UI checks have a limit and waits cost one call** (asked 2026-12-27) — user: "48million token i a lot and i do nto think we had some task which can use that much token, looks like something was wrong. platform should be autonom and not ask me , it has main orchetsrator agent and model which can make a direction , go ahead". Size: small. Risk: the hook refuses more calls, in every project with a board. Phase: qa. After: `A card cannot run away with tokens`. Scratchpad: `docs/superpowers/scratchpads/ui-checks-have-a-limit-and-waits-cost-one-call.md`. Branch: `feat/ui-checks-have-a-limit-and-waits-cost-one-call`.
  Accept: after limits.ui_minutes (5 by default, 0 is none) a card agent's next browser, screenshot or simulator look is refused with the way on, asking nobody, while tests, builds and git pass; a second short sleep in a row is refused with the way to wait in one call, and a waiting loop passes; on a card marked UI yes the agent reports one early picture, which the Lead looks at before the review and may turn the direction once
  Prompt: Second part of the card A card cannot run away with tokens: limit UI checking to 5 minutes by default (a setting) for every project; on a UI card the orchestrator looks at one early picture before the full checks; waiting for a build or simulator costs one call instead of many. Where code cannot enforce one, say so and make it one short rule. The orchestrator decides at a limit and never asks the user.

## Card

user: "48million token i a lot and i do nto think we had some task which can use that much token, looks like something was wrong. platform should be autonom and not ask me , it has main orchetsrator agent and model which can make a direction , go ahead" (asked 2026-12-27). Size: small. Spec and plan: ## Plan below. Second slice of the card shipped as v0.88.0.

## Prompt

Second part of the card A card cannot run away with tokens: limit UI checking to 5 minutes by default (a setting) for every project; on a UI card the orchestrator looks at one early picture before the full checks; waiting for a build or simulator costs one call instead of many. Where code cannot enforce one, say so and make it one short rule. The orchestrator decides at a limit and never asks the user.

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
- [x] fix 9, a slug such as add-screenshot-button read as a look, and fix 10, inline python or node code that only edits a file read as a look — 305b121
- [x] rebased on main, touched groups green
- [ ] ship

## Decisions

- my call (lead): the early picture is looked at by the orchestrator, not sent to the user; the orchestrator may send the agent back once with a changed direction — why: the user said the platform decides
- my call (lead): when the UI minutes are used up the agent stops checking and ships with the unproven part named in the evidence and the release notes; something seen to be broken is fixed or goes back to Doing, never shipped as unproven — why: that is the user's own rule in the ocean project (2026-12-25), without the part that asks the user to test

- my call: UI time is the run time of a recognised call plus at most 30 s of the agent's reaction to it, over all agents of the card — why: the rest of the gap is writing the next command or code
- my call: a call that builds and looks in one command is not counted but is refused when the minutes are used up — why: building does not count, and the two parts cannot be told apart in the log
- my call: scripts outside the repository are read for look commands; the project's own scripts are not — why: ocean's checks ran in throwaway scripts, and a project's test run must not be disturbed
- my call: the second plain sleep in a row is refused, a loop never is — why: measured in ocean, 221 pure waits read 19M tokens; runs of three or more were only 5
- my call: the slot comes back in `pick`, when it first sees the held card over its limit with no direction left — why: `forget` runs there too, so it happens once; a card held for another reason gives none
- my call: the Lead commits a stopped worktree's files, code only names them — why: code cannot tell a secret file
- my call: `websocket` counts as starting a browser — why: without it fix 10 would have let a node one-liner that takes a picture over the browser's debug port go uncounted
- my call: Python or node text inside a command that only edits files and starts no browser is no look, even if it names one — why: the replay on old logs showed scratchpad saves counted as looks
- my call: a "Not proven" proof gets an open box, and it does not block the ship — why: the ship gate reads the evidence's state file, not the boxes
- my call: at the third stuck verdict the Lead does what it does at a third limit stop, on HOLD with `HOLD: stuck 3 times in <phase>.` — why: one way for both; a `--cards` run does not get this slot back

## Open findings

Known limits, not fixed:
- A here-document that writes a Playwright test can be taken for a look after the limit; the Edit tool passes.
- `steps.py:276` counts only `[x]` boxes when a card's proofs file is lost, so a "Not proven" item then blocks the ship.
- After a third stuck verdict a `--cards` run does not get its slot back (`reference.md:30`), so the run can end there.
- A second `Autocompact is thrashing` can still end in "Waits on you".

## Tests

`python3 skills/kanban/board.py selftest limits watch archive git gates paths parallel scrum`: "board.py: selftest passed (archive gates git limits parallel paths scrum watch)" on 305b121, rebased on main. The new cases were red first. The full suite was not run: `board.py ship` runs it once.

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

- Tests: `python3 skills/kanban/board.py selftest limits watch archive git gates paths parallel scrum` -> board.py: selftest passed (archive gates git limits parallel paths scrum watch) (on 305b121)
- Diff: 16 files changed, 418 insertions(+), 52 deletions(-)
- Commits: 305b121 fix(limits): a slug with a dash before screenshot, and inline code that only edits a file, are no look; 785ba43 fix(limits): count only the agent's own rows of its log; 3e2cd3a fix(limits): looks inside here-documents, inline code and just-written scripts count; browser clicks are no loop; the platform decides on a stuck card; 7091caa The third stop goes on by itself, and a ship is never reported as over its limit; 157135f Rules: UI checks, one waiting call, and the early picture the Lead looks at; 043db0f UI checks stop at limits.ui_minutes, and a second short sleep in a row is sent to one waiting call
- Open findings: Known limits, not fixed: - A here-document that writes a Playwright test can be taken for a look after the limit; the Edit tool passes. - `steps.py:276` counts only `[x]` boxes when a card's proofs file is lost, so a "Not proven" item then blocks the ship. - After a third stuck verdict a `--cards` run does not get its slot back (`reference.md:30`), so the run can end there. - A second `Autocompact is thrashing` can still end in "Waits on you".
- [x] after limits.ui_minutes (5 by default, 0 is none) a card agent's next browser, screenshot or simulator look is refused with the way on, asking nobody, while tests, builds and git pass — live with ui_minutes 1 and a real browser, before the last three fixes: refused at 1.2 of 1 minutes, then unit tests and git commit passed and the agent asked nothing; screenshot and simulator commands, builds, the default 5 and 0 are shown by the limits tests on the final code
- [x] a second short sleep in a row is refused with the way to wait in one call, and a waiting loop passes — seen live before the fixes; on the final code by the limits tests, with an edit between two sleeps passing
- [ ] on a card marked UI yes the agent reports one early picture, which the Lead looks at before the review and may turn the direction once — Not proven: the rule is in the texts of the card agent and the Lead, but no live run showed them following it, and code does not enforce it

## Retro

- Slowed us: a live run with a real agent log showed rows the unit tests did not have, two QA runs were lost to my own incomplete test boards, and the last check found two everyday commands read as looks
- Fix waves: 1 after review, plus one fix from live QA and two from the last check
- Open findings at ship: Known limits, not fixed: - A here-document that writes a Playwright test can be taken for a look after the limit; the Edit tool passes. - `steps.py:276` counts only `[x]` boxes when a card's proofs file is lost, so a "Not proven" item then blocks the ship. - After a third stuck verdict a `--cards` run does not get its slot back (`reference.md:30`), so the run can end there. - A second `Autocompact is thrashing` can still end in "Waits on you".

## Release

This version replaces v0.88.0.
- UI checks have a limit: 5 minutes for each card, all agents, pictures and repeats together. Then the next browser, screenshot or simulator look is refused. The agent does not ask you: it goes on and names what it did not get to see. Tests, builds and git still run.
- Change it with `limits.ui_minutes` in `.claude/kanban.json`; 0 is no limit.
- What code still does not see: checks that run in the background, checks inside the project's own scripts and tests, and some scripts that use their own helper file. The other way round, a command that writes a browser test into a file can be refused after the limit; writing the file with the editor works. One long script can run over, since only the next look is refused. A command that builds and looks is not counted, only refused once the minutes are used up.
- Waiting costs one call: a second short sleep in a row is refused, and the message shows how to wait in one command. A loop that waits passes.
- On a card marked `UI: yes` the agent reports one early picture. The Lead looks at it before the review and may change the direction once. This is a rule for the agents; code does not enforce it.
- A card that is stuck three times no longer waits for you: the Lead gives it a new direction. This too is a rule.
- "Not proven" items now have an open box in the evidence.
- Fixes to v0.88.0: a card that is shipping is not reported as over its limit; a `--cards` run gets its slot back when a card stops for the third time; the third stop names uncommitted files so they are saved; saving with `SHA=$(git ...)` is allowed at a limit.
