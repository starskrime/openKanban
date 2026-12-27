# Scratchpad: A card cannot run away with tokens

## Card
user: "48million token i a lot and i do nto think we had some task which can use that much token, looks like something was wrong. platform should be autonom and not ask me , it has main orchetsrator agent and model which can make a direction , go ahead" (asked 2026-12-27, two messages). Size: small (slice 1 of 2). Spec: none; plan: below.

## Prompt
Stop a card from using far more tokens and time than its work needs, enforced by code and without asking the user: the orchestrator decides. Refuse to reuse a card agent for a new stage or another card; give each card a token and time limit (start from 10M tokens read or 2 hours, set in kanban.json); at the limit the agent saves its state and stops, and the orchestrator picks the direction itself (fresh agent, narrower scope, split, or ship with the unproven part named) and records it as my call; limit UI checking to 5 minutes for every project; on a UI card the orchestrator looks at one early picture before the full checks; waiting for a build or simulator costs one call, not many. Only irreversible acts the run did not approve still wait for the user. Check: replayed on the numbers of ocean's mini-app-bar-shrinks card, the limits would have stopped it early, and a normal card is not disturbed.

## Branch
feat/a-card-cannot-run-away-with-tokens

## Worktree
.claude/worktrees/a-card-cannot-run-away-with-tokens

## Head
5a92130

## Step

7 Review: report in

## Steps
none

## Done
- [x] size
- [x] Task 1 refuse agent reuse — 5a92130
- [x] Task 2 count and limit — 5a92130
- [x] Task 3 the Lead's direction and the third stop — 5a92130
- [x] Task 4 watch, settings text, role rules — 5a92130
- [ ] review
- [ ] tests
- [ ] ship

## In flight
none

## Next action

Fix the findings that are real, in one round; then QA and ship.

## Decisions
- the user: the platform is autonomous, it does not ask; the orchestrator gives the direction at a limit
- my call (lead): the limits are settings in kanban.json with defaults of 10M tokens read and 2 hours per card — why: the median ocean card read about 10M after 0.84.2 with heavier agents; check the default against real cards before keeping it
- my call (lead): the early picture is looked at by the orchestrator, not sent to the user — why: the user said not to ask

- my call: defaults 20M tokens and 240 minutes of working time, not 10M and 2 hours — why: of 31 ocean cards since 12-21, 17 were over 10M and 12 over 2 hours; 3 were over 20M and 3 over 4 hours, the runaway one among them (72.6M, 676 min with its reused agent)
- my call: working time is each agent's own time, a gap counting at most 10 minutes — why: a pause or a sleeping laptop is not work, and no foreground command runs longer
- my call: after a stop each new agent gets half a limit more, twice; the third stop takes the card out — why: a card cannot loop on limits, and nobody is asked
- my call: only card agents are stopped, the reviewer is counted but not stopped — why: a review cut in half is paid and lost
- my call: slice 1 only (reuse refusal, limits); UI time limit, first picture and one-call waits are a follow-on card
- my call: the direction is a line `my call (limit <n>): ...` under Decisions, checked by the hook at dispatch — why: it makes the Lead write its decision
- my call: at the limit git, board.py (not selftest), Edit, Write and .md reads still pass — why: that is what saving needs; a test run chained after git also passes (shortcut noted in limits.py)
- my call: a card in Phase ship is exempt at every stop, also from the third-stop refusal — why: a ship whose agent died must be finished
- my call (lead): after the third stop the work goes on without the user: the Lead carries the branch into the first smaller card and repoints After: lines, instead of a bare HOLD — why: the user said the platform decides, and both the finished work and the cards waiting on it would be stranded
- my call (lead): an unnamed dispatch counts as the only in-flight card's when it is a card agent; any other agent type counts, and is stopped, only when its description names the card — why: the two reviews disagreed; an Explore helper must not be refused, and an unnamed card agent must not be missed

## Plan
1. SendMessage guard: the agent's stage is recorded at its first call; refuse when its card left flight, another card is named, or the stage is past.
2. kanban/limits.py: count each agent's transcript from where the last call stopped (one small file per agent in the git dir), limits from kanban.json, refuse at the limit except saving calls; never during ship.
3. Dispatch guard: direction line needed at stops 1 and 2, none after 3; pick from Backlog starts a fresh count.
4. watch shows use and an agent that goes on past its limit; reference, SKILL, card-lead, README; live check.

## Open findings

- known limit: MCP tools (browser) are not in the hook's matcher, so a browser agent is stopped at its next Bash, Grep, Glob or image Read; the follow-on card covers UI checks
- known limit: a card the Lead takes to the Backlog by hand without HOLD and picks again starts at zero
- Findings, worst first. Paths are under `/Users/bakirtalibov/Desktop/claude-kanban/.claude/worktrees/a-card-cannot-run-away-with-tokens/skills/kanban/`.
- `kanban/limits.py:20`: `\bgit\b` also matches a folder name, so in a repo under `~/git/`, `cd /Users/x/git/app && npm test` counts as saving. Bash with absolute paths is then never stopped, and the watch's "worked on past its limit" check never sees it. Fix: match git only as a command (`(?:^|[;&|(\s])git\s`) or `.git/info/exclude`, and add that path to the test.
- `kanban/limits.py:153` with `forget` (line 28): a re-pick (gate approved, HOLD lifted) deletes the stop count, but the old `my call (limit 1):` line stays in the scratchpad. The next stop is number 1 again, so an agent starts with no new direction, which breaks that Accept item. Fix: on forget, keep how many direction lines exist and require one more; test re-pick, limit, dispatch.
- `kanban/limits.py:151`, `reference.md:36`: the third stop asks nobody, but it strands work. `pick` skips HOLD until the user lifts it, cards added at stop 1 with `--after` wait for the held card to ship, and the smaller cards are not told about its unmerged branch.
- Judgement: ending the agents fits "autonom and not ask me"; the bare HOLD does not. Fix (text only): the Lead names the held branch in the first smaller card, which builds on it, and repoints `After:` lines to that card.
- `kanban/hooks.py:306` (small): with one card in flight, any unmarked dispatch counts as that card's, so an Explore helper is refused at the limit and the text never mentions `other:`. Fix: check only card agent types and calls that name the card.
- `kanban/limits.py:179` (small): a nudge "card: fix the header" reads as card `fix` and is refused. Fix: count only in-flight slugs, as `_named` does.
- No wrong refusal found for a project without a board, the reviewer, parallel cards, a ship, a run release or a paused board; edits and commits pass at the limit. No guard was removed and nothing irreversible was added. The 20M / 240 min defaults are explained by the measurements.
- Verdict: changes needed. Fix the first three before ship; the two small ones are one-line changes in the same pass.
- Not checked: I ran no tests. The third stop and a browser agent were never tried live, and MCP browser calls pass the limit (the follow-on card covers UI checks).
- All five were found by reading the code; I ran nothing. Paths are under `/Users/bakirtalibov/Desktop/claude-kanban/.claude/worktrees/a-card-cannot-run-away-with-tokens/skills/kanban/`.
- 1. **Accept broken after a second pick.** `kanban/flow.py:264`: every pick runs `forget`, which clears both the sums and the stop number, but the scratchpad keeps its old `my call (limit 1)` and `(limit 2)` lines. After HOLD is lifted, or after Blocked, approve and pick, `dispatch_reason` (`limits.py:153`) accepts those lines, so two more agents start with no new direction. Fix: on pick, retire the old lines (e.g. rename them `my call (earlier limit n)`), and call `forget` only for a HOLD release or a new card, so an approval gate does not reset the count.
- 2. **Helper agents have no limit.** `kanban/limits.py:129`: only `:card` and `:card-ui` agents are checked. A `card:<slug>: tests` agent of any other type is counted but never stopped, and the watch stays silent. The original case had a 7M test agent like this. Fix: exempt only `:reviewer`, and state it in reference § Limits.
- 3. **An agent can work past the limit unseen.** `kanban/limits.py:133`: `SAVING` passes any command containing the word `git`, such as `git status; npm test`, and Edit always passes. These calls return before `.limit` is written, so `ignored()` never fires and `watch --until-stuck` never says "over limit", although its help text promises it. Fix: write `first`/`last` before the saving return, after the `_shipping` check.
- 4. **Unnamed agents are missed at `parallel: 1`, the default.** `kanban/limits.py:37`: with one card in flight the hook accepts a dispatch without `card:<slug>`, but `_agent` then returns None. That agent is never counted or stopped, and its reuse is never refused. Fix: with no `card:` or `other:` prefix, fall back to the only in-flight slug.
- 5. **Low: the WIP commit is left behind.** `card.md:22`: the agent commits `wip(kanban): limit`, but only the Lead's Resume soft-resets a WIP tip, and a limit stop never goes through Resume. Fix: add `git reset --soft HEAD~1` for the fresh agent to reference § Limits.
- Sound: parallel hooks on one agent's count file (each write is self-consistent), stage and other-card refusals, bad settings and unreadable transcripts, and no guard removed. The tests do not cover findings 1 to 4; add one assert for each.
- Not checked: whether `SendMessage` to an agent by name, not id, skips the reuse guard (`_agent` looks up the id only). Accepted risk: `Phase: ship` is written by hand and has no limit.
- Verdict: changes needed. Fix 1 to 4 before QA; 5 can go in the same pass.

## Tests
- board.py selftest limits watch tokens locks parallel reads board skillsets scrum gates groups paths: passed on 5a92130; full suite not run (release does)
- hook time, 25 calls each: 0.064 s before, 0.064 s after; first count of a 105 MB transcript 0.33 s once
- replay of 212 real cards: same count as the web board on every agent; mini-app-bar-shrinks (72.6M, 676 min) stops at 20M; 19 cards over a limit in all history, none of openKanban's own (most 15.1M)
- live, haiku with --plugin-dir: agent at its limit refused, it saved and committed; next dispatch refused with "stop 1 of 3"; nudge passed; next-stage message refused
- not live: the third stop, browser agent

## External state
none

## Notes
- The case, measured 2026-12-27 from the transcripts of ocean's mini-app-bar-shrinks (plugin 0.84.2, Opus): about 45M cached tokens read for a small UI card. Card agent 37M (04:20 to 18:55 UTC), a test agent 7M, two reviews 0.7M.
- The card agent made 445 calls over that card and a second one, about 106k tokens re-read per call, 14 compactions near 168k.
- Cause 1: the Lead used SendMessage to give the same agent its next stage ("Your next stage is fix, QA and ship") and later a different card. The flow says a fresh agent per stage, but nothing enforces it. The hook already sees SendMessage; a nudge or an answer to the agent in its own stage must still pass.
- Cause 2: about 25M of the 37M came after the first version and its review fixes were built, in checking. 87 pictures were opened over both cards.
- Cause 3: over both cards, 84 calls that mostly waited for builds or the simulator read about 10M.
- Cause 4: two rounds of frame measurements stopped before the thing they measured happened.
- Cause 5: the design was turned round after it was built and reviewed, when the user first saw a picture.
- Cause 6: the full test suite was requested about 10 times by message to one test agent.
- `board.py watch` knows idle, looping and over SLE only; no verdict for tokens. The web board already shows a card's tokens so far (cached reads counted).
- The held card "Idea: Per-card token and cost budget with a circuit breaker" covers part of this: name it in the release notes, leave it on HOLD.
- The installed plugin is 0.84.2: a live check needs --plugin-dir on the worktree.

## Release
none

## Ledger
none
