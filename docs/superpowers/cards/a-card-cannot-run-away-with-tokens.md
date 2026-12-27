# Scratchpad: A card cannot run away with tokens

## Card line

- **A card cannot run away with tokens** (asked 2026-12-27) — user: "48million token i a lot and i do nto think we had some task which can use that much token, looks like something was wrong. platform should be autonom and not ask me , it has main orchetsrator agent and model which can make a direction , go ahead". Size: small. Risk: a wrong refusal in the hook stops work in every project. Phase: qa. Scratchpad: `docs/superpowers/scratchpads/a-card-cannot-run-away-with-tokens.md`. Branch: `feat/a-card-cannot-run-away-with-tokens`.
  Prompt: Stop a card from using far more tokens and time than its work needs, enforced by code and without asking the user: the orchestrator decides. Refuse to reuse a card agent for a new stage or another card; give each card a token and time limit (start from 10M tokens read or 2 hours, set in kanban.json); at the limit the agent saves its state and stops, and the orchestrator picks the direction itself (fresh agent, narrower scope, split, or ship with the unproven part named) and records it as my call; limit UI checking to 5 minutes for every project; on a UI card the orchestrator looks at one early picture before the full checks; waiting for a build or simulator costs one call, not many. Only irreversible acts the run did not approve still wait for the user. Check: replayed on the numbers of ocean's mini-app-bar-shrinks card, the limits would have stopped it early, and a normal card is not disturbed.
  Accept: a message that gives a card agent its next stage or another card is refused and names board.py brief while a nudge in its own stage and a message to any other agent pass; at limits.tokens or limits.minutes (kanban.json) a card's agent is told to save and stop and can still commit, and the next one starts only after the Lead wrote its direction, never after a third stop; board.py watch shows what each card used, and a missing setting or an unreadable transcript never blocks a call

## Card

user: "48million token i a lot and i do nto think we had some task which can use that much token, looks like something was wrong. platform should be autonom and not ask me , it has main orchetsrator agent and model which can make a direction , go ahead" (asked 2026-12-27, two messages). Size: small (slice 1 of 2). Spec: none; plan: below.

## Prompt

Stop a card from using far more tokens and time than its work needs, enforced by code and without asking the user: the orchestrator decides. Refuse to reuse a card agent for a new stage or another card; give each card a token and time limit (start from 10M tokens read or 2 hours, set in kanban.json); at the limit the agent saves its state and stops, and the orchestrator picks the direction itself (fresh agent, narrower scope, split, or ship with the unproven part named) and records it as my call; limit UI checking to 5 minutes for every project; on a UI card the orchestrator looks at one early picture before the full checks; waiting for a build or simulator costs one call, not many. Only irreversible acts the run did not approve still wait for the user. Check: replayed on the numbers of ocean's mini-app-bar-shrinks card, the limits would have stopped it early, and a normal card is not disturbed.

## Steps

none

## Done

- [x] size
- [x] Task 1 refuse agent reuse — 5a92130
- [x] Task 2 count and limit — 5a92130
- [x] Task 3 the Lead's direction and the third stop — 5a92130
- [x] Task 4 watch, settings text, role rules — 5a92130
- [x] review: 8 findings fixed in one round — 0eb03f5
- [x] QA live: 2 findings fixed — 28a3cc4, 82d7cb9
- [x] tests
- [ ] ship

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
- my call: two defects the live QA showed in the third stop were fixed, not recorded — why: both left the user to act, which fix 6 rules out: `HOLD:` on a line of its own was not seen by pick (the stopped card was resumed and the run asked the user), and the first smaller card's review threw the finished work of the stopped branch away

## Open findings

- known limit: MCP tools (browser) are not in the hook's matcher, so a browser agent is stopped at its next Bash, Read, Grep or Glob; the follow-on card covers UI checks
- known limit: Edit and Write outside backlog.md are not hooked, so they are not recorded; the next Bash or Read is
- known limit: `Phase: ship` is written by hand and has no limit
- not this card, seen in three live runs: `board.py add --help` makes a card called "--help" and commits it
- QA accident, repaired: test agents of two runs, whose plugin was loaded from this repo's worktree, took this repo for their project and made three local commits on main (e86d8dd, b480218, b6ce198: two scratchpads only); reverted in 3d3849c, and the ship pushed all four, so they are in the history on GitHub (no secrets, no net change); later runs used a copy of the plugin outside the repo

## Tests

- board.py selftest limits watch tokens locks parallel reads board skillsets scrum gates groups paths: passed on 5a92130; full suite not run (release does)
- hook time, 25 calls each: 0.064 s before, 0.064 s after; first count of a 105 MB transcript 0.33 s once
- replay of 212 real cards: same count as the web board on every agent; mini-app-bar-shrinks (72.6M, 676 min) stops at 20M; 19 cards over a limit in all history, none of openKanban's own (most 15.1M)
- on 82d7cb9: board.py selftest archive board gates git groups limits locks moves parallel paths reads scrum skillsets tokens watch web: passed; full suite not run (release does)
- live, haiku, throwaway projects with a bare origin; no question tool was used in any of them:
  - first stop (limit 0.52M): the agent saved and stopped in QA, the Lead wrote its direction, a fresh agent went on, a second stop and direction, and a fresh agent shipped v0.1.0 (main and tag on origin)
  - third stop (seeded with two stops used): the Lead put the card on HOLD, split it and repointed After:; pick took the smaller card, which began on the stopped branch and shipped v0.1.0 with the finished --lines and the new --chars; pick went on with the next one. Before the two fixes the run asked the user, or dropped --lines
  - ordinary work: a project without a board, an unnamed Explore and an `other:` helper beside a card at its limit: nothing refused. A paused board refuses an unnamed helper as it did before
  - release under way, by calling the hook directly: the shipping card's agent, git push, the reviewer, a helper and the Lead pass; another card at its limit is still stopped
- hook time on 82d7cb9, median of 25: 0.067 s before, 0.068 s after
- ship, first try: stopped, as the evidence named `board.py` without its path (exit 127); not a code failure, the command is corrected
- not live: a browser agent, the time limit (minutes), a real 20M card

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

## Retro

- Slowed us: One review fix round, then the live QA found two defects in the third stop that the unit tests missed; test agents also committed into this repo because their plugin was loaded from a path inside it.
- Fix waves: 0
- Open findings at ship: - known limit: MCP tools (browser) are not in the hook's matcher, so a browser agent is stopped at its next Bash, Read, Grep or Glob; the follow-on card covers UI checks - known limit: Edit and Write outside backlog.md are not hooked, so they are not recorded; the next Bash or Read is - known limit: `Phase: ship` is written by hand and has no limit - not this card, seen in three live runs: `board.py add --help` makes a card called "--help" and commits it - QA accident, repaired: test agents of two runs, whose plugin was loaded from this repo's worktree, took this repo for their project and made three local commits on main (e86d8dd, b480218, b6ce198: two scratchpads only); reverted in 3d3849c, and the ship pushed all four, so they are in the history on GitHub (no secrets, no net change); later runs used a copy of the plugin outside the repo
Lesson candidate: Load the plugin for live test runs from a copy outside this repo, so test agents have no path into the real board.

## Evidence

- Tests: `python3 skills/kanban/board.py selftest archive board gates git groups limits locks moves parallel paths reads scrum skillsets tokens watch web` -> board.py: selftest passed (archive board gates git groups limits locks moves parallel paths reads scrum skillsets tokens watch web) (on 82d7cb9)
- Diff: 16 files changed, 612 insertions(+), 19 deletions(-)
- Commits: 82d7cb9 limits: HOLD on a line of its own holds the card too; wording rule; 28a3cc4 limits: the finished work of a stopped card ships with the first smaller card; 0eb03f5 Limits: only real saving passes, helpers count, and a card starts at zero only after a HOLD; 6a94888 A card agent works one stage, and a card stops at its token or time limit
- Open findings: - known limit: MCP tools (browser) are not in the hook's matcher, so a browser agent is stopped at its next Bash, Read, Grep or Glob; the follow-on card covers UI checks - known limit: Edit and Write outside backlog.md are not hooked, so they are not recorded; the next Bash or Read is - known limit: `Phase: ship` is written by hand and has no limit - not this card, seen in three live runs: `board.py add --help` makes a card called "--help" and commits it - QA accident, repaired: test agents of two runs, whose plugin was loaded from this repo's worktree, took this repo for their project and made three local commits on main (e86d8dd, b480218, b6ce198: two scratchpads only); reverted in 3d3849c, and the ship pushed all four, so they are in the history on GitHub (no secrets, no net change); later runs used a copy of the plugin outside the repo
- Note: branch not rebased on main
- [x] a message that gives a card agent its next stage or another card is refused and names board.py brief while a nudge in its own stage and a message to any other agent pass — live with Haiku: a next-stage message was refused with the text naming board.py brief, a nudge in the same stage went through; another card and a message to other agents were checked by the selftest, not live
- [x] at limits.tokens or limits.minutes (kanban.json) a card's agent is told to save and stop and can still commit, and the next one starts only after the Lead wrote its direction, never after a third stop — live with Haiku at tiny token limits: the agent was told to stop, committed its work and stopped; the next agent started after the Lead wrote its own direction, twice, and the card shipped v0.1.0 with no question; after a third stop no agent started, the card was split and the smaller one shipped the finished work and its own; the minutes limit was checked by the selftest, not live
- [x] board.py watch shows what each card used, and a missing setting or an unreadable transcript never blocks a call — watch printed used 0.2M tokens: ok and used 1.9M tokens in 15 min: over limit; the hook let the call pass with no limits setting, a broken kanban.json, and a missing, garbage and unreadable transcript

## Release

- A card can no longer run away with tokens. Each card has a limit over all its agents, reviews included: 20M tokens (cached reads count) or 240 minutes of work. Change it in `.claude/kanban.json`: `"limits": {"tokens": 20000000, "minutes": 240}`; `0` means no limit.
- At the limit the card's agent saves its work and stops. Nobody asks you: the orchestrator writes down how the card goes on (a narrower step, a smaller slice, or ship what is proven) and a fresh agent gets half a limit more. This can happen twice.
- At the third stop the card goes on HOLD and what is left becomes smaller cards. The first one starts from the finished work and ships it, and the board goes on with it. You need to do nothing.
- Card agents are no longer reused for the next stage or for another card, a main cause of the 48M card: every call read the whole old conversation again. A nudge to an agent in its own stage still passes.
- A ship, a review and helpers that are not the card's are not stopped. A missing setting or an unreadable log blocks nothing.
- `board.py watch` shows what each card in flight has used.
- `HOLD:` on a line of its own under a card now holds it too.
- Not covered yet: browser tools are not stopped by themselves, only at the agent's next command, file read or search. A time limit for UI checks comes in a follow-on card.
- This covers part of the held idea "Per-card token and cost budget with a circuit breaker"; that card stays on HOLD.
