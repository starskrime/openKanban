# Scratchpad: Retro counts Blocked waits by column, not commit subject

## Card
user (asked 2026-12-05): "go" (to the bug found while shipping v0.49.0: board.py retro counts every commit whose subject contains "blocked" as a Blocked wait). Size: small. Spec: none. Plan: none.

## Prompt
board.py retro (kanban/retro.py:44) counts a Blocked wait for every commit whose subject contains the word blocked, so a card with Blocked in its title (e.g. Scrum loop leftovers, v0.49.0) gets one wait per commit. Count real entries into the Blocked column instead, from the card's column timeline (metrics_events / backlog_events in kanban/metrics.py: a step where Blocked appears in its columns and was not there before). Failing selftest first: a card titled with Blocked that never entered Blocked has 0 waits, and a card that went to Blocked twice has 2. Approved by the user (go) on 2026-12-05.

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
- [ ] build
- [ ] review
- [ ] tests
- [ ] ship

## In flight
none

## Next action
Write the Accept line, make the worktree, failing test first.

## Decisions
none

## Open findings
none

## Tests
none

## External state
none

## Notes
- kanban/retro.py:44: waits = sum(1 for t in card_timeline(...) if re.search(r'\bblocked\b', t['subject'], re.I)).
- Blocked-move commit subjects vary (e.g. 'backlog.md: <title> blocked — ...', '... moved to Blocked (web)'), so subject matching is fragile; metrics_events (kanban/metrics.py:90) gives {title: [[ts, columns]]}.
- v0.49.0 story count was corrected by hand (4 -> 0).

## Release
none
