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
49c70266ca3dea99385572526cdbe411a32e0b66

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
- [x] review: 8 findings fixed in one round — 49c7026
- [ ] tests
- [ ] ship

## In flight
none

## Next action
QA live in throwaway folders (haiku, --plugin-dir on the worktree): first stop to ship, third stop, ordinary work; then evidence, Release, ship.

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

- my call: a chain passes at the limit only when each part is git, board.py or plain text work (cd, echo, cat, sed ...) — why: a list of what may pass is short, a list of what is work is not
- my call: pick starts a held card at zero when it sees the HOLD, and the web board's release does too — why: by hand the HOLD is just deleted text
- my call: what an agent was first counted for stays its card — why: an unnamed card agent must not become the next card's
- SendMessage by name, checked live: the Agent tool has no name parameter, and a name, description, type, `agent-<id>` or short id reaches nobody; only the id works, also with spaces round it, which slipped past the guard and is closed

## Plan
1. SendMessage guard: the agent's stage is recorded at its first call; refuse when its card left flight, another card is named, or the stage is past.
2. kanban/limits.py: count each agent's transcript from where the last call stopped (one small file per agent in the git dir), limits from kanban.json, refuse at the limit except saving calls; never during ship.
3. Dispatch guard: direction line needed at stops 1 and 2, none after 3; pick from Backlog starts a fresh count.
4. watch shows use and an agent that goes on past its limit; reference, SKILL, card-lead, README; live check.

## Open findings
- known limit: MCP tools (browser) are not in the hook's matcher, so a browser agent is stopped at its next Bash, Read, Grep or Glob; the follow-on card covers UI checks
- known limit: Edit and Write outside backlog.md are not hooked, so they are not recorded; the next Bash or Read is
- known limit: `Phase: ship` is written by hand and has no limit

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
