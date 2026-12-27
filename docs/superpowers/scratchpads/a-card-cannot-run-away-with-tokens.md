# Scratchpad: A card cannot run away with tokens

## Card
user: "48million token i a lot and i do nto think we had some task which can use that much token, looks like something was wrong. platform should be autonom and not ask me , it has main orchetsrator agent and model which can make a direction , go ahead" (asked 2026-12-27, two messages). Size: ?. Spec and plan: none yet.

## Prompt
Stop a card from using far more tokens and time than its work needs, enforced by code and without asking the user: the orchestrator decides. Refuse to reuse a card agent for a new stage or another card; give each card a token and time limit (start from 10M tokens read or 2 hours, set in kanban.json); at the limit the agent saves its state and stops, and the orchestrator picks the direction itself (fresh agent, narrower scope, split, or ship with the unproven part named) and records it as my call; limit UI checking to 5 minutes for every project; on a UI card the orchestrator looks at one early picture before the full checks; waiting for a build or simulator costs one call, not many. Only irreversible acts the run did not approve still wait for the user. Check: replayed on the numbers of ocean's mini-app-bar-shrinks card, the limits would have stopped it early, and a normal card is not disturbed.

## Branch
none

## Worktree
none

## Head
none

## Step
3 Size

## Steps
none

## Done
- [ ] size
- [ ] build
- [ ] review
- [ ] tests
- [ ] ship

## In flight
none

## Next action
Read hooks.py, watch.py, tokens.py (transcript_usage) and flow.py brief, and how the web board counts a card's tokens (v0.84.0), then size the card.

## Decisions
- the user: the platform is autonomous, it does not ask; the orchestrator gives the direction at a limit
- my call (lead): the limits are settings in kanban.json with defaults of 10M tokens read and 2 hours per card — why: the median ocean card read about 10M after 0.84.2 with heavier agents; check the default against real cards before keeping it
- my call (lead): the early picture is looked at by the orchestrator, not sent to the user — why: the user said not to ask

## Open findings
none

## Tests
none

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
