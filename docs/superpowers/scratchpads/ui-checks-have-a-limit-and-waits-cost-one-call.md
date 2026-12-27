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

7 Review: report in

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

Fix the findings that are real, in one round; then QA and ship.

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

- Two fixes are needed before QA; I read the code and tests but ran nothing.
- High, `skills/kanban/kanban/watch.py:47`:** `hooks.json` now sends browser calls to `heartbeat`, which hashes only command, description, prompt, file_path, path, pattern, glob and offset. Any three `browser_click` or `computer` calls in a row therefore hash the same, whatever they click. If the agent's cwd is its worktree (common in this project's agent logs), the watch says "looping". Lead rule 12 then nudges, stops the agent, and at the third verdict sets Blocked "Waits on you: stuck", so healthy UI QA stops the run and asks the user. Fix: for `mcp__` tools hash the whole `tool_input` (`json.dumps(asked, sort_keys=True)`). Add a watch test: three different clicks are ok, three identical ones are looping.
- Medium, `skills/kanban/kanban/limits.py:29`:** the last `LOOKS` pattern matches a browser name anywhere in the line. So `pytest --browser chromium --screenshot only-on-failure` (pytest-playwright flags) counts as a look: its run time uses the UI minutes, and it is refused after 5. This breaks the Accept item "tests pass". Fix: require the browser name in the program's own name, and add this command to the `no` list in `selftest_looks`.
- Low, `skills/kanban/kanban/limits.py:328`:** Edit and Write are hooked only for `backlog.md`, so sleep, edit a file, sleep is refused as "in a row". The agent can recover with a loop. Fix: also clear `naps` in `_count` when the transcript shows another tool call in between.
- v0.88.0 findings: all four are fixed and tested (the ship exemption in `ignored`, the slot back on a budget of 1, the dirty worktree at the third stop, `SHA=$(...)`).
- Checked with no problem found: reviewer, Lead, other cards, paused board, no board, bad settings, ship at a limit, builds, git, waiting loops.
- Accept: the early picture and its one turn are text rules only, with no test. A non-UI card that opens pictures is refused only after 5 minutes of looking, and its other work goes on.
- Not checked: whether Claude Code matches the new `hooks.json` pattern live. Try one real browser call in QA.
- Verdict: changes needed. Fix the High and Medium findings with their tests; the Low one is optional. No second review is needed if those tests pass.
- Findings (nothing run; read from the diff, the code, its callers and tests, and old card-agent logs):
- 1. **Medium, breaks the first Accept item:** `skills/kanban/kanban/limits.py:146`. `looks()` drops here-documents and opens scripts before the command has written them. After the limit, `cat > $P/rec.sh <<'E' … simctl io … E; $P/rec.sh` still passes if the file is new, or is judged on its old text. `python3 - <<'E' … page.screenshot() … E` and `node -e "…"` are neither refused nor counted. The first form is real: ocean `agent-a4d3d256f58c7c4d9.jsonl:82`. `card.md:24` does not list this gap, and card-lead rule 17 ("one foreground script") steers agents into it. Fix: when a command also runs a script or interpreter, match `SCRIPT_LOOK` on its here-document bodies and `-e`/`-c` text. Test all three forms, and keep the write-only `cat > qa.sh` case as no look.
- 2. **Low:** `skills/kanban/kanban/watch.py:47`. Browser calls now reach `heartbeat`, which hashes only the tool name for them. With a cwd inside the card's worktree, three different `browser_click` calls read as "looping", and the Lead nudges or stops a working agent. The ocean card-agent call I opened had the main checkout as cwd, so this should be rare. Fix: hash the whole `tool_input` for `mcp__` tools, with a watch test.
- 3. **Low:** `skills/kanban/card.md:23-24`. A command that builds and looks is never counted (`limits.py:240`), but the text says simulator commands are. Fix: say so in one clause.
- 4. **Low:** `skills/kanban/kanban/ship.py:601`. A "Not proven: …" proof is written as a ticked `- [x]`, so the card's story shows it as done. Fix: write `- [ ]` for proofs starting "Not proven", after checking who reads those boxes.
- v0.88.0 findings, all four fixed: 1 `ignored` skips a shipping card, and a waiting ship restarts its five minutes; 2 `pick` gives the slot back, and `forget` then stops a second return (tested on a budget of 1); 3 a dirty worktree is named in the refusal and in `reference.md`; 4 `SHA=$(…)` saves pass, and `X=$(npm test)` is still refused.
- Unproven by tests: the early picture, its one turn, and "seen broken is never not proven" are rules only. No lost work, cut-off ship or removed guard found.
- Verdict: changes needed. Fix 1 before QA; 2 to 4 are small enough for the same round.
- Not checked: the test runs and live hook behaviour. Risk: until 1 is fixed, the 5 minutes can be passed without the agent meaning to.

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
